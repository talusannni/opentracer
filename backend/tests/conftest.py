import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.db.database import SessionLocal, engine
from app.models.user import User
from app.models.api_key import APIKey
import secrets
from datetime import datetime, timedelta
import json


@pytest.fixture
def client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


@pytest.fixture
def db():
    """Create a database session for testing"""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def test_user(db: Session):
    """Create or get a test user"""
    user = db.query(User).filter(User.username == "test_user").first()
    if not user:
        from app.core.auth import get_password_hash
        user = User(
            id=secrets.token_urlsafe(16),
            username="test_user",
            email="test@example.com",
            password_hash=get_password_hash("ExamplePass123!"),
            is_active=True,
            is_admin=False
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@pytest.fixture
def admin_user(db: Session):
    """Create or get an admin user"""
    user = db.query(User).filter(User.username == "admin").first()
    if not user:
        from app.core.auth import get_password_hash
        user = User(
            id=secrets.token_urlsafe(16),
            username="admin",
            email="admin@example.com",
            password_hash=get_password_hash("ChangeMe123!"),
            is_active=True,
            is_admin=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@pytest.fixture
def auth_token(client: TestClient, admin_user):
    """Get an authentication token for the admin user"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "admin",
            "password": "ChangeMe123!"
        }
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def test_api_key(db: Session, admin_user):
    """Create a test API key"""
    from app.core.auth import get_password_hash
    key = f"ct_{secrets.token_urlsafe(32)}"
    key_hash = get_password_hash(key)
    key_prefix = key[:8]
    
    api_key = APIKey(
        id=secrets.token_urlsafe(16),
        name="Test API Key",
        key_prefix=key_prefix,
        key_hash=key_hash,
        permissions=json.dumps(["read:traces", "write:traces"]),
        user_id=admin_user.id,
        is_active=True,
        expires_at=None
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    return {
        "key": key,
        "id": api_key.id,
        "name": api_key.name,
        "permissions": json.loads(api_key.permissions)
    }


@pytest.fixture
def expired_api_key(db: Session, admin_user):
    """Create an expired API key"""
    from app.core.auth import get_password_hash
    key = f"ct_{secrets.token_urlsafe(32)}"
    key_hash = get_password_hash(key)
    key_prefix = key[:8]
    
    api_key = APIKey(
        id=secrets.token_urlsafe(16),
        name="Expired API Key",
        key_prefix=key_prefix,
        key_hash=key_hash,
        permissions=json.dumps(["read:traces"]),
        user_id=admin_user.id,
        is_active=True,
        expires_at=datetime.utcnow() - timedelta(days=1)  # Expired yesterday
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    return key


@pytest.fixture
def revoked_api_key(db: Session, admin_user):
    """Create a revoked API key"""
    from app.core.auth import get_password_hash
    key = f"ct_{secrets.token_urlsafe(32)}"
    key_hash = get_password_hash(key)
    key_prefix = key[:8]
    
    api_key = APIKey(
        id=secrets.token_urlsafe(16),
        name="Revoked API Key",
        key_prefix=key_prefix,
        key_hash=key_hash,
        permissions=json.dumps(["read:traces"]),
        user_id=admin_user.id,
        is_active=False,  # Revoked
        expires_at=None
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    return key


@pytest.fixture
def regular_user_token(client: TestClient, test_user):
    """Get an authentication token for a regular user"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "test_user",
            "password": "ExamplePass123!"
        }
    )
    assert response.status_code == 200
    return response.json()["access_token"]
