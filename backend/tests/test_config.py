import pytest
from pydantic import ValidationError

from app.config import Settings


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        (
            '["http://localhost:5173", "https://app.example"]',
            ["http://localhost:5173", "https://app.example"],
        ),
        (
            "http://localhost:5173, https://app.example/",
            ["http://localhost:5173", "https://app.example"],
        ),
    ],
)
def test_cors_origins_accepts_json_or_comma_separated(
    monkeypatch: pytest.MonkeyPatch,
    raw_value: str,
    expected: list[str],
) -> None:
    monkeypatch.setenv("CORS_ORIGINS", raw_value)

    settings = Settings(_env_file=None)

    assert settings.cors_origins == expected


def test_cors_origins_rejects_wildcard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "*")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
