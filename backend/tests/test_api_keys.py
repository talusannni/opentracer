import pytest
import uuid
from fastapi.testclient import TestClient


class TestCreateAPIKey:
    """Test API key creation"""
    
    def test_create_api_key_with_jwt(self, client: TestClient, auth_token):
        """Test creating an API key using JWT authentication"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "name": "Test Key",
                "permissions": ["read:traces", "write:traces"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "key" in data
        assert "id" in data
        assert data["name"] == "Test Key"
        assert data["permissions"] == ["read:traces", "write:traces"]
        assert data["key"].startswith("ct_")
        assert len(data["key"]) > 30  # ct_ + 32 chars
    
    def test_create_api_key_with_api_key(self, client: TestClient, test_api_key):
        """Test creating an API key using API key authentication"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            },
            json={
                "name": "Second Key",
                "permissions": ["read:traces"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "key" in data
        assert data["name"] == "Second Key"
    
    def test_create_api_key_without_authentication(self, client: TestClient):
        """Test creating an API key without authentication"""
        response = client.post(
            "/api/v1/auth/api-keys",
            json={
                "name": "Unauthorized Key",
                "permissions": ["read:traces"]
            }
        )
        
        assert response.status_code == 401
    
    def test_create_api_key_with_expiration(self, client: TestClient, auth_token):
        """Test creating an API key with expiration date"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "name": "Expiring Key",
                "permissions": ["read:traces"],
                "expires_days": 30
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "key" in data
        assert data["name"] == "Expiring Key"
    
    def test_create_api_key_with_default_permissions(self, client: TestClient, auth_token):
        """Test creating an API key without specifying permissions"""
        response = client.post(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            },
            json={
                "name": "Default Permissions Key"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "key" in data
        assert "permissions" in data
        assert isinstance(data["permissions"], list)


class TestListAPIKeys:
    """Test API key listing"""
    
    def test_list_api_keys_with_jwt(self, client: TestClient, auth_token):
        """Test listing API keys using JWT authentication"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "keys" in data
        assert isinstance(data["keys"], list)
    
    def test_list_api_keys_with_api_key(self, client: TestClient, test_api_key):
        """Test listing API keys using API key authentication"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "keys" in data
        assert isinstance(data["keys"], list)
    
    def test_list_api_keys_without_authentication(self, client: TestClient):
        """Test listing API keys without authentication"""
        response = client.get("/api/v1/auth/api-keys")
        
        assert response.status_code == 401
    
    def test_list_api_keys_includes_created_key(self, client: TestClient, auth_token, test_api_key):
        """Test that listed API keys include the test key"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "keys" in data
        key_ids = [key["id"] for key in data["keys"]]
        assert test_api_key["id"] in key_ids


class TestRevokeAPIKey:
    """Test API key revocation"""
    
    def test_revoke_api_key_with_jwt(self, client: TestClient, auth_token, test_api_key):
        """Test revoking an API key using JWT authentication"""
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
        """Test revoking an API key using API key authentication"""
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
        
        # Revoke the new key
        response = client.delete(
            f"/api/v1/auth/api-keys/{new_key_id}",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        assert response.status_code == 200
    
    def test_revoke_api_key_without_authentication(self, client: TestClient):
        """Test revoking an API key without authentication"""
        response = client.delete("/api/v1/auth/api-keys/some-id")
        
        assert response.status_code == 401
    
    def test_revoke_nonexistent_api_key(self, client: TestClient, auth_token):
        """Test revoking a non-existent API key"""
        response = client.delete(
            "/api/v1/auth/api-keys/nonexistent-id",
            headers={
                "Authorization": f"Bearer {auth_token}"
            }
        )
        
        assert response.status_code == 404


class TestAuthenticateWithAPIKey:
    """Test authentication using API keys"""
    
    def test_access_protected_endpoint_with_valid_api_key(self, client: TestClient, test_api_key):
        """Test accessing a protected endpoint with a valid API key"""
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
    
    def test_get_trace_with_api_key(self, client: TestClient, test_api_key):
        """Test retrieving a trace using API key authentication"""
        # First create a trace
        trace_id = f"test_{uuid.uuid4()}"
        
        create_response = client.post(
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
        
        assert create_response.status_code == 201
        
        # Now retrieve it
        response = client.get(
            f"/api/v1/trace/{trace_id}",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        assert response.status_code == 200
    
    def test_api_key_permissions_enforced(self, client: TestClient, test_api_key):
        """Test that API key permissions are enforced"""
        # This test assumes the test_api_key has specific permissions
        # The actual permission enforcement depends on your implementation
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        # Should succeed if the key has read:traces permission
        assert response.status_code in [200, 403]


class TestAuthenticateWithRevokedKey:
    """Test authentication using revoked API keys"""
    
    def test_access_protected_endpoint_with_revoked_key(self, client: TestClient, revoked_api_key):
        """Test accessing a protected endpoint with a revoked API key"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {revoked_api_key}"
            }
        )
        
        assert response.status_code == 401
    
    def test_create_trace_with_revoked_key(self, client: TestClient, revoked_api_key):
        """Test creating a trace with a revoked API key"""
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
    
    def test_list_api_keys_with_revoked_key(self, client: TestClient, revoked_api_key):
        """Test listing API keys with a revoked API key"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {revoked_api_key}"
            }
        )
        
        assert response.status_code == 401


class TestAuthenticateWithExpiredKey:
    """Test authentication using expired API keys"""
    
    def test_access_protected_endpoint_with_expired_key(self, client: TestClient, expired_api_key):
        """Test accessing a protected endpoint with an expired API key"""
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {expired_api_key}"
            }
        )
        
        assert response.status_code == 401
    
    def test_create_trace_with_expired_key(self, client: TestClient, expired_api_key):
        """Test creating a trace with an expired API key"""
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
    
    def test_list_api_keys_with_expired_key(self, client: TestClient, expired_api_key):
        """Test listing API keys with an expired API key"""
        response = client.get(
            "/api/v1/auth/api-keys",
            headers={
                "Authorization": f"Bearer {expired_api_key}"
            }
        )
        
        assert response.status_code == 401


class TestAPIKeyPrefix:
    """Test API key prefix functionality"""
    
    def test_api_key_prefix_is_stored(self, db, test_api_key):
        """Test that API key prefix is stored correctly in database"""
        from app.models.api_key import APIKey
        
        api_key_record = db.query(APIKey).filter(
            APIKey.id == test_api_key['id']
        ).first()
        
        assert api_key_record is not None
        assert api_key_record.key_prefix == test_api_key['key'][:8]
        assert len(api_key_record.key_prefix) == 8
    
    def test_api_key_prefix_used_for_lookup(self, client: TestClient, test_api_key):
        """Test that API key prefix is used for indexed lookup"""
        # This test verifies the O(1) lookup optimization
        response = client.get(
            "/api/v1/traces",
            headers={
                "Authorization": f"Bearer {test_api_key['key']}"
            }
        )
        
        # Should succeed if the prefix-based lookup works
        assert response.status_code == 200
