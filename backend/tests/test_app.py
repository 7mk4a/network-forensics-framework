from fastapi.testclient import TestClient

from nff.api.main import app


def test_openapi_lists_health():
    response = TestClient(app).get("/openapi.json")
    assert response.status_code == 200
    assert "/health" in response.json()["paths"]
