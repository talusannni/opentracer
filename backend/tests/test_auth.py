import pytest
import uuid
from fastapi.testclient import TestClient


class TestLoginSuccess:
    """Test successful login scenarios"""
    
    def test_login_with_valid_credentials(self, client: TestClient, admin_user):
        """Test login with valid username and password"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "admin",
                "password": "ChangeMe123!"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert "user" in data
        assert data["user"]["username"] == "admin"
        assert data["user"]["email"] == admin_user.email
    
    def test_login_returns_valid_token_structure(self, client: TestClient, admin_user):
        """Test that login returns a properly structured JWT token"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "admin",
                "password": "ChangeMe123!"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Token should be a non-empty string
        assert len(data["access_token"]) > 0
        assert isinstance(data["access_token"], str)
        
        # Token should be JWT format (3 parts separated by dots)
        parts = data["access_token"].split(".")
        assert len(parts) == 3


class TestLoginFailure:
    """Test login failure scenarios"""
    
    def test_login_with_invalid_username(self, client: TestClient):
        """Test login with non-existent username"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "nonexistent",
                "password": "ExamplePass123!"
            }
        )
        
        assert response.status_code == 401
        assert "detail" in response.json()
    
    def test_login_with_invalid_password(self, client: TestClient, admin_user):
        """Test login with valid username but invalid password"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "admin",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == 401
        assert "detail" in response.json()
    
    def test_login_with_missing_username(self, client: TestClient):
        """Test login without username"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "password": "ExamplePass123!"
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_login_with_missing_password(self, client: TestClient):
        """Test login without password"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "admin"
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_login_with_empty_credentials(self, client: TestClient):
        """Test login with empty username and password"""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "",
                "password": ""
            }
        )
        
        assert response.status_code == 422  # Validation error


class TestJWTAuthentication:
    """Test JWT token authentication"""
    
    def test_access_protected_endpoint_with_valid_jwt(self, client: TestClient, auth_token):
        """Test accessing a protected endpoint with valid JWT token"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 200
    
    def test_access_protected_endpoint_without_token(self, client: TestClient):
        """Test accessing a protected endpoint without authentication"""
        response = client.get("/api/v1/traces")
        
        assert response.status_code == 401
    
    def test_access_protected_endpoint_with_invalid_token(self, client: TestClient):
        """Test accessing a protected endpoint with invalid token"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "Bearer invalid_token_here"
            }
        )
        
        assert response.status_code == 401
    
    def test_access_protected_endpoint_with_malformed_token(self, client: TestClient):
        """Test accessing a protected endpoint with malformed token"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "Bearer not.a.valid.jwt"
            }
        )
        
        assert response.status_code == 401
    
    def test_access_protected_endpoint_with_expired_token(self, client: TestClient):
        """Test accessing a protected endpoint with expired token"""
        # This would require creating an expired token manually
        # For now, we test with a clearly invalid token
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE2MjAwMDAwMDB9.invalid"
            }
        )
        
        assert response.status_code == 401
    
    def test_create_trace_with_jwt(self, client: TestClient, auth_token):
        """Test creating a trace using JWT authentication"""
        trace_id = f"test_{uuid.uuid4()}"
        
        response = client.post(
            "/api/v1/trace",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "trace_id": trace_id,
                "span_id": "span1",
                "type": "llm_call",
                "name": "test_trace",
                "status": "success",
                "input": {"prompt": "test"},
                "output": {"response": "test"},
                "extra": {}
            }
        )
        
        assert response.status_code == 201


class TestAPIKeyAuthentication:
    """Test API key authentication"""
    
    def test_access_protected_endpoint_with_valid_api_key(self, client: TestClient, test_api_key):
        """Test accessing a protected endpoint with valid API key"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        assert response.status_code == 200
    
    def test_create_trace_with_api_key(self, client: TestClient, test_api_key):
        """Test creating a trace using API key authentication"""
        trace_id = f"test_{uuid.uuid4()}"
        
        response = client.post(
            "/api/v1/trace",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            },
            json={
                "trace_id": trace_id,
                "span_id": "span1",
                "type": "llm_call",
                "name": "test_trace",
                "status": "success",
                "input": {"prompt": "test"},
                "output": {"response": "test"},
                "extra": {}
            }
        )
        
        assert response.status_code == 201
    
    def test_api_key_prefix_stored_correctly(self, db, test_api_key):
        """Test that API key prefix is stored correctly"""
        from app.models.api_key import APIKey
        
        api_key_record = db.query(APIKey).filter(
            APIKey.id == test_api_key['id']
        ).first()
        
        assert api_key_record is not None
        assert api_key_record.key_prefix == test_api_key['key'][:8]
        assert len(api_key_record.key_prefix) == 8


class TestExpiredAPIKey:
    """Test expired API key scenarios"""
    
    def test_access_with_expired_api_key(self, client: TestClient, expired_api_key):
        """Test accessing a protected endpoint with expired API key"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {expired_api_key}"
            }
        )
        
        assert response.status_code == 401
    
    def test_create_trace_with_expired_api_key(self, client: TestClient, expired_api_key):
        """Test creating a trace with expired API key"""
        trace_id = f"test_{uuid.uuid4()}"
        
        response = client.post(
            "/api/v1/trace",
            headers={
                "Authorization": f"Bearer {expired_api_key}"
            },
            json={
                "trace_id": trace_id,
                "span_id": "span1",
                "type": "llm_call",
                "name": "test_trace",
                "status": "success",
                "input": {"prompt": "test"},
                "output": {"response": "test"},
                "extra": {}
            }
        )
        
        assert response.status_code == 401


class TestRevokedAPIKey:
    """Test revoked API key scenarios"""
    
    def test_access_with_revoked_api_key(self, client: TestClient, revoked_api_key):
        """Test accessing a protected endpoint with revoked API key"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {revoked_api_key}"
            }
        )
        
        assert response.status_code == 401
    
    def test_create_trace_with_revoked_api_key(self, client: TestClient, revoked_api_key):
        """Test creating a trace with revoked API key"""
        trace_id = f"test_{uuid.uuid4()}"
        
        response = client.post(
            "/api/v1/trace",
            headers={
                "Authorization": f"Bearer {revoked_api_key}"
            },
            json={
                "trace_id": trace_id,
                "span_id": "span1",
                "type": "llm_call",
                "name": "test_trace",
                "status": "success",
                "input": {"prompt": "test"},
                "output": {"response": "test"},
                "extra": {}
            }
        )
        
        assert response.status_code == 401


class TestInvalidAPIKey:
    """Test invalid API key scenarios"""
    
    def test_access_with_invalid_api_key_format(self, client: TestClient):
        """Test accessing with API key that doesn't start with ct_"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "Bearer invalid_key_format"
            }
        )
        
        assert response.status_code == 401
    
    def test_access_with_too_short_api_key(self, client: TestClient):
        """Test accessing with API key that's too short"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "Bearer ct_abc"
            }
        )
        
        assert response.status_code == 401
    
    def test_access_with_nonexistent_api_key(self, client: TestClient):
        """Test accessing with API key that doesn't exist"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "Bearer ct_nonexistent_key_12345678901234567890"
            }
        )
        
        assert response.status_code == 401
    
    def test_access_without_bearer_prefix(self, client: TestClient):
        """Test accessing with API key without Bearer prefix"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": "ct_some_key_here"
            }
        )
        
        assert response.status_code == 401


class TestPermissionEnforcement:
    """Test permission enforcement"""
    
    def test_admin_can_create_api_key(self, client: TestClient, auth_token):
        """Test that admin users can create API keys"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "name": "Admin Test Key",
                "permissions": ["read:traces", "write:traces"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "key" in data
        assert data["name"] == "Admin Test Key"
    
    def test_regular_user_can_create_api_key(self, client: TestClient, regular_user_token):
        """Test that regular users can create API keys"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {regular_user_token}"
            },
            json={
                "name": "User Test Key",
                "permissions": ["read:traces"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "key" in data
        assert data["name"] == "User Test Key"
    
    def test_list_api_keys_requires_authentication(self, client: TestClient):
        """Test that listing API keys requires authentication"""
        response = client.get("/api/v1/auth/api-keys")
        
        assert response.status_code == 401
    
    def test_list_api_keys_with_jwt(self, client: TestClient, auth_token):
        """Test listing API keys with JWT token"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "keys" in data
    
    def test_list_api_keys_with_api_key(self, client: TestClient, test_api_key):
        """Test listing API keys with API key"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "keys" in data
    
    def test_revoke_api_key_with_jwt(self, client: TestClient, auth_token, test_api_key):
        """Test revoking an API key with JWT token"""
        response = client.delete(
            f"/api/v1/auth/api-keys/{test_api_key['id']}",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
    
    def test_revoke_api_key_with_api_key(self, client: TestClient, test_api_key):
        """Test revoking an API key with API key authentication"""
        # First create another key to revoke
        create_response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            },
            json={
                "name": "Key to Revoke",
                "permissions": ["read:traces"]
            }
        )
        
        assert create_response.status_code == 200
        new_key_id = create_response.json()["id"]
        
        # Now revoke it
        response = client.delete(
            f"/api/v1/auth/api-keys/{new_key_id}",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        assert response.status_code == 200
    
    def test_cannot_revoke_other_users_api_key(self, client: TestClient, regular_user_token, test_api_key):
        """Test that users cannot revoke other users' API keys"""
        response = client.delete(
            f"/api/v1/auth/api-keys/{test_api_key['id']}",
            headers={
                "Authorization": f"Bearer {regular_user_token}"
            }
        )
        
        assert response.status_code == 404  # Not found (belongs to different user)


class TestTokenRefresh:
    """Test token refresh functionality"""
    
    def test_refresh_token_with_valid_token(self, client: TestClient, auth_token):
        """Test refreshing a valid token"""
        response = client.post(
            "/api/v1/auth/refresh",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_refresh_token_without_authentication(self, client: TestClient):
        """Test refreshing token without authentication"""
        response = client.post("/api/v1/auth/refresh")
        
        assert response.status_code == 401


class TestAPIKeyCreation:
    """Test API key creation scenarios"""
    
    def test_create_api_key_with_custom_permissions(self, client: TestClient, auth_token):
        """Test creating API key with custom permissions"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "name": "Custom Permissions Key",
                "permissions": ["read:traces", "write:traces", "delete:traces"],
                "expires_days": 30
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["permissions"] == ["read:traces", "write:traces", "delete:traces"]
    
    def test_create_api_key_with_expiration(self, client: TestClient, auth_token):
        """Test creating API key with expiration date"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "name": "Expiring Key",
                "permissions": ["read:traces"],
                "expires_days": 7
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "key" in data
    
    def test_create_api_key_without_authentication(self, client: TestClient):
        """Test creating API key without authentication"""
        response = client.post(
            "/api/v1/auth/api-keys",
            json={
                "name": "Unauthorized Key",
                "permissions": ["read:traces"]
            }
        )
        
        assert response.status_code == 401
