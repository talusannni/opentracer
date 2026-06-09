import uuid

from fastapi.testclient import TestClient

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app

client = TestClient(app)


def get_token():
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "admin",
            "password": "ChangeMe123!"
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def test_create_and_get_trace():

    token = get_token()

    trace_id = f"test_{uuid.uuid4()}"

    create_response = client.post(
        "/api/v1/trace",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "trace_id": trace_id,
            "span_id": "span1",
            "type": "llm_call",
            "name": "integration_test",
            "status": "success",
            "input": {
                "prompt": "hello"
            },
            "output": {
                "response": "world"
            },
            "extra": {}
        }
    )

    assert create_response.status_code == 201

    get_response = client.get(
        f"/api/v1/trace/{trace_id}",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert get_response.status_code == 200

    data = get_response.json()

    assert len(data) > 0

    assert data[0]["trace_id"] == trace_id

    assert data[0]["name"] == "integration_test"