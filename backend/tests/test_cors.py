from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def build_client() -> TestClient:
    settings = Settings(
        cors_origins=["https://speechkids.example"],
        _env_file=None,
    )
    return TestClient(create_app(settings))


def test_allowed_origin_receives_cors_header() -> None:
    response = build_client().get(
        "/health",
        headers={"Origin": "https://speechkids.example"},
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"] == "https://speechkids.example"
    )


def test_disallowed_origin_does_not_receive_cors_header() -> None:
    response = build_client().get(
        "/health",
        headers={"Origin": "https://no-permitido.example"},
    )

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
