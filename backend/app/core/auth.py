from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationException, AuthorizationException
from app.db.database import get_db
from app.models.user import User as UserModel
from app.models.api_key import APIKey

# Password hashing
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# JWT token handling
security = HTTPBearer(auto_error=False)
optional_security = HTTPBearer(auto_error=False)


class TokenData(BaseModel):
    user_id: Optional[str] = None
    username: Optional[str] = None
    permissions: list = []


class User(BaseModel):
    id: str
    username: str
    email: str
    permissions: list


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Optional[Dict[str, Any]] = None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> TokenData:
    """Verify JWT token and return token data"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        permissions: list = payload.get("permissions", [])
        username: Optional[str] = payload.get("username")
        
        if user_id is None:
            raise AuthenticationException("Invalid token: missing user ID")
        
        return TokenData(user_id=user_id, username=username, permissions=permissions)
    
    except JWTError as e:
        raise AuthenticationException(f"Invalid token: {str(e)}")


async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security), db: Session = Depends(get_db), request: Request = None) -> User:
    """Get current authenticated user - supports both JWT and API key authentication"""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    
    # Get client IP for rate limiting
    client_ip = "unknown"
    if request:
        client_ip = request.client.host if request.client else "unknown"
    
    try:
        # Check if token is an API key (starts with "ct_")
        if token.startswith("ct_"):
            # API key authentication
            from app.services.api_key_service import APIKeyService
            api_key_obj = await APIKeyService.verify_api_key(db, token, client_ip)
            
            # Fetch user from database
            user = db.query(UserModel).filter(UserModel.id == api_key_obj.user_id).first()
            
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User account is inactive",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            # Get permissions from API key
            import json
            permissions = json.loads(api_key_obj.permissions)
            
            return User(
                id=user.id,
                username=user.username,
                email=user.email,
                permissions=permissions
            )
        else:
            # JWT authentication
            token_data = verify_token(token)
            
            # Fetch user from database
            user = db.query(UserModel).filter(UserModel.id == token_data.user_id).first()
            
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User account is inactive",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            # Get user permissions
            permissions = get_user_permissions(user)
            
            return User(
                id=user.id,
                username=user.username,
                email=user.email,
                permissions=permissions
            )
    
    except AuthenticationException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_optional(credentials: Optional[HTTPAuthorizationCredentials] = Depends(optional_security), db: Session = Depends(get_db)) -> Optional[User]:
    """Get current authenticated user (optional - returns None if not authenticated) - supports both JWT and API key authentication"""
    if credentials is None:
        return None
    
    token = credentials.credentials
    
    try:
        # Check if token is an API key (starts with "ct_")
        if token.startswith("ct_"):
            # API key authentication
            from app.services.api_key_service import APIKeyService
            api_key_obj = await APIKeyService.verify_api_key(db, token)
            
            # Fetch user from database
            user = db.query(UserModel).filter(UserModel.id == api_key_obj.user_id).first()
            
            if not user or not user.is_active:
                return None
            
            # Get permissions from API key
            import json
            permissions = json.loads(api_key_obj.permissions)
            
            return User(
                id=user.id,
                username=user.username,
                email=user.email,
                permissions=permissions
            )
        else:
            # JWT authentication
            token_data = verify_token(token)
            
            # Fetch user from database
            user = db.query(UserModel).filter(UserModel.id == token_data.user_id).first()
            
            if not user or not user.is_active:
                return None
            
            # Get user permissions
            permissions = get_user_permissions(user)
            
            return User(
                id=user.id,
                username=user.username,
                email=user.email,
                permissions=permissions
            )
    
    except AuthenticationException:
        return None


def require_permissions(required_permissions: list):
    """Decorator to require specific permissions"""
    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        user_permissions = set(current_user.permissions)
        required = set(required_permissions)
        
        if not required.issubset(user_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        
        return current_user
    
    return permission_checker


CORE_ADMIN_PERMISSIONS = [
    "read:traces", "write:traces", "delete:traces",
    "replay:create", "replay:read", "replay:execute",
    "read:filters", "write:filters",
    "monitoring:read", "monitoring:write",
    "admin",
]


def get_user_permissions(user: UserModel) -> list[str]:
    """Get permissions for a user based on their admin status"""
    if user.is_admin:
        return CORE_ADMIN_PERMISSIONS
    else:
        # Basic user permissions
        return ["read:traces", "write:traces", "replay:read"]
