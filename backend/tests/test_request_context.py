from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_generated_request_id_is_returned() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"]


def test_valid_supplied_request_id_is_preserved() -> None:
    request_id = "123e4567-e89b-12d3-a456-426614174000"

    response = client.get("/health", headers={"X-Request-ID": request_id})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id
