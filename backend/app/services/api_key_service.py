# app/services/api_key_service.py

from sqlalchemy.orm import Session
from app.models.api_key import APIKey
from app.core.auth import get_password_hash, verify_password
from app.core.exceptions import ValidationException, AuthenticationException
from app.core.logging import logger
from app.core.rate_limiting import record_api_key_failure, reset_api_key_failures
import secrets
from datetime import datetime, timedelta
import json

class APIKeyService:
    
    @staticmethod
    async def create_api_key(db: Session, user_id: str, name: str, permissions: list, expires_days: int = None):
        """Create a new API key"""
        try:
            # Generate API key
            key = f"ct_{secrets.token_urlsafe(32)}"
            key_hash = get_password_hash(key)
            key_prefix = key[:8]  # Extract first 8 characters for indexed lookup
            
            expires_at = None
            if expires_days:
                expires_at = datetime.utcnow() + timedelta(days=expires_days)
            
            api_key = APIKey(
                id=secrets.token_urlsafe(16),
                name=name,
                key_prefix=key_prefix,
                key_hash=key_hash,
                permissions=json.dumps(permissions),
                user_id=user_id,
                expires_at=expires_at
            )
            
            db.add(api_key)
            db.commit()
            db.refresh(api_key)
            
            logger.info(f"Created API key '{name}' for user {user_id}")
            return {"key": key, "id": api_key.id, "name": name, "permissions": permissions}
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create API key: {str(e)}")
            raise ValidationException("API key creation failed")
    
    @staticmethod
    async def verify_api_key(db: Session, api_key: str, client_ip: str = "unknown") -> APIKey:
        """Verify API key and return key object"""
        try:
            # Extract prefix for indexed lookup
            if len(api_key) < 8:
                logger.warning(f"Invalid API key format: too short")
                raise AuthenticationException("Invalid API key")
            
            key_prefix = api_key[:8]
            
            # Query keys with matching prefix (indexed lookup)
            # Also include keys with NULL prefix for backward compatibility
            keys = db.query(APIKey).filter(
                (APIKey.key_prefix == key_prefix) | (APIKey.key_prefix == None),
                APIKey.is_active == True
            ).all()
            
            for key in keys:
                if verify_password(api_key, key.key_hash):
                    # Check expiration
                    if key.expires_at and key.expires_at < datetime.utcnow():
                        key.is_active = False
                        db.commit()
                        continue
                        
                    # Update last used
                    key.last_used_at = datetime.utcnow()
                    db.commit()
                    
                    # Reset failure count on successful validation
                    reset_api_key_failures(key_prefix, client_ip)
                    
                    logger.info(f"API key '{key.name}' verified successfully")
                    return key
            
            # Record failure for rate limiting
            if record_api_key_failure(key_prefix, client_ip):
                logger.warning(f"API key throttled for {key_prefix} from {client_ip}")
                raise AuthenticationException("Too many failed API key attempts. Please try again later.")
            
            logger.warning(f"Invalid API key provided")
            raise AuthenticationException("Invalid API key")
            
        except AuthenticationException:
            raise
        except Exception as e:
            logger.error(f"API key verification error: {str(e)}")
            raise AuthenticationException("API key verification failed")
    
    @staticmethod
    async def get_user_api_keys(db: Session, user_id: str) -> list:
        """Get all API keys for a user"""
        try:
            keys = db.query(APIKey).filter(
                APIKey.user_id == user_id,
                APIKey.is_active == True
            ).all()
            
            return [
                {
                    "id": key.id,
                    "name": key.name,
                    "permissions": json.loads(key.permissions),
                    "created_at": key.created_at,
                    "expires_at": key.expires_at,
                    "last_used_at": key.last_used_at
                }
                for key in keys
            ]
            
        except Exception as e:
            logger.error(f"Failed to get API keys for user {user_id}: {str(e)}")
            raise ValidationException("Failed to retrieve API keys")
    
    @staticmethod
    async def revoke_api_key(db: Session, user_id: str, api_key_id: str) -> bool:
        """Revoke an API key"""
        try:
            api_key = db.query(APIKey).filter(
                APIKey.id == api_key_id,
                APIKey.user_id == user_id
            ).first()
            
            if not api_key:
                raise ValidationException("API key not found")
            
            api_key.is_active = False
            db.commit()
            
            logger.info(f"Revoked API key '{api_key.name}' for user {user_id}")
            return True
            
        except ValidationException:
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to revoke API key: {str(e)}")
            raise ValidationException("Failed to revoke API key")
    
    @staticmethod
    async def get_api_key_permissions(db: Session, api_key: str) -> list:
        """Get permissions for an API key"""
        try:
            key_obj = await APIKeyService.verify_api_key(db, api_key)
            return json.loads(key_obj.permissions)
            
        except Exception as e:
            logger.error(f"Failed to get API key permissions: {str(e)}")
            return []
