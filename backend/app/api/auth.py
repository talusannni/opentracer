# app/api/auth.py

from sqlalchemy.orm import Session
from pydantic import BaseModel, field_validator, EmailStr
import re

from app.db.database import get_db
from app.services.user_service import UserService
from app.services.api_key_service import APIKeyService

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from typing import Any, Optional

from app.core.auth import create_access_token, Token, get_current_user, get_user_permissions, User, get_password_hash
from app.core.config import settings
from app.core.logging import logger
from app.core.rate_limiting import limiter, get_rate_limit
import secrets

router = APIRouter()


class UserRegister(BaseModel):
    username: str
    email: str
    password: str
    full_name: Optional[str] = None

    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Password cannot be empty')
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Email cannot be empty')
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, v):
            raise ValueError('Invalid email format')
        return v.lower()


class APIKeyCreate(BaseModel):
    name: str
    permissions: Optional[list] = None
    expires_days: Optional[int] = None


class APIKeyResponse(BaseModel):
    key: str
    id: str
    name: str
    permissions: list


@router.post(
    "/register",
    response_model=Token,
    summary="Register new user",
    description="Register a new user account and receive an access token.",
    tags=["Authentication"],
    responses={
        200: {"description": "Registration successful"},
        400: {"description": "Invalid input or duplicate user"},
        500: {"description": "Registration failed"}
    }
)
@limiter.limit(get_rate_limit("register"))
async def register_user(
    request: Request,
    user_data: UserRegister,
    db: Session = Depends(get_db)
) -> Any:
    """
    Register a new user account.
    
    - **username**: Unique username
    - **email**: Valid email address
    - **password**: User password (will be hashed)
    - **full_name**: Optional full name
    """
    try:
        from app.models.user import User
        
        # Check for duplicate username
        existing_user = db.query(User).filter(User.username == user_data.username).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists"
            )
        
        # Check for duplicate email
        existing_email = db.query(User).filter(User.email == user_data.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists"
            )
        
        # Create new user
        new_user = User(
            id=secrets.token_urlsafe(16),
            username=user_data.username,
            email=user_data.email,
            password_hash=get_password_hash(user_data.password),
            full_name=user_data.full_name,
            is_active=True,
            is_verified=False,
            is_admin=False
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # Get user permissions
        permissions = get_user_permissions(new_user)
        
        # Generate JWT token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": new_user.id, "username": new_user.username, "permissions": permissions},
            expires_delta=access_token_expires
        )
        
        logger.info(f"User {new_user.username} registered successfully")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user={
                "id": new_user.id,
                "username": new_user.username,
                "email": new_user.email
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post(
    "/login",
    response_model=Token,
    summary="Authenticate user",
    description="Authenticate with username and password to receive an access token.",
    tags=["Authentication"],
    responses={
        200: {"description": "Authentication successful"},
        401: {"description": "Invalid credentials"}
    }
)
@limiter.limit(get_rate_limit("login"))
async def login_for_access_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests.
    
    - **username**: User username
    - **password**: User password
    """
    try:
        user = UserService.authenticate(
            db,
            form_data.username,
            form_data.password
        )
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Get user's actual permissions from database
        permissions = get_user_permissions(user)
        
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.id, "username": user.username, "permissions": permissions},
            expires_delta=access_token_expires
        )
        
        logger.info(f"User {user.username} authenticated successfully")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user={
                "id": user.id,
                "username": user.username,
                "email": user.email
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )


@router.post(
    "/refresh",
    response_model=Token,
    summary="Refresh access token",
    description="Refresh an existing access token to extend its validity.",
    tags=["Authentication"],
    responses={
        200: {"description": "Token refreshed successfully"},
        401: {"description": "Invalid token"}
    }
)
async def refresh_token(
    current_user: Any = Depends(get_current_user)
) -> Any:
    """
    Refresh access token using current valid token.
    """
    try:
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": current_user.id, "permissions": current_user.permissions},
            expires_delta=access_token_expires
        )
        
        logger.info(f"Token refreshed for user {current_user.username}")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=current_user.model_dump() if current_user is not None else None
        )
    
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.post(
    "/api-keys",
    response_model=APIKeyResponse,
    summary="Create API key",
    description="Create a new API key for the authenticated user.",
    tags=["API Keys"],
    responses={
        200: {"description": "API key created successfully"},
        401: {"description": "Not authenticated"}
    }
)
async def create_api_key(
    api_key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Create a new API key for the authenticated user.
    
    - **name**: Name for the API key
    - **permissions**: List of permissions (optional, defaults to user's permissions)
    - **expires_days**: Number of days until expiration (optional)
    """
    try:
        # Use user's permissions if not specified
        permissions = api_key_data.permissions
        if permissions is None:
            permissions = get_user_permissions(db.query(User).filter(User.id == current_user.id).first())
        
        result = await APIKeyService.create_api_key(
            db,
            user_id=current_user.id,
            name=api_key_data.name,
            permissions=permissions,
            expires_days=api_key_data.expires_days
        )
        
        logger.info(f"API key '{api_key_data.name}' created for user {current_user.username}")
        
        return APIKeyResponse(
            key=result["key"],
            id=result["id"],
            name=result["name"],
            permissions=result["permissions"]
        )
    
    except Exception as e:
        logger.error(f"API key creation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API key creation failed"
        )


@router.get(
    "/api-keys",
    summary="List API keys",
    description="List all API keys for the authenticated user.",
    tags=["API Keys"],
    responses={
        200: {"description": "API keys retrieved successfully"},
        401: {"description": "Not authenticated"}
    }
)
async def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    List all API keys for the authenticated user.
    """
    try:
        keys = await APIKeyService.get_user_api_keys(db, current_user.id)
        
        logger.info(f"Retrieved {len(keys)} API keys for user {current_user.username}")
        
        return {"keys": keys}
    
    except Exception as e:
        logger.error(f"API key list error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve API keys"
        )


@router.delete(
    "/api-keys/{api_key_id}",
    summary="Revoke API key",
    description="Revoke an API key by ID.",
    tags=["API Keys"],
    responses={
        200: {"description": "API key revoked successfully"},
        401: {"description": "Not authenticated"},
        404: {"description": "API key not found"}
    }
)
async def revoke_api_key(
    api_key_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    Revoke an API key by ID.
    """
    try:
        success = await APIKeyService.revoke_api_key(db, current_user.id, api_key_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        
        logger.info(f"API key {api_key_id} revoked for user {current_user.username}")
        
        return {"message": "API key revoked successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API key revocation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke API key"
        )
