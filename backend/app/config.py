import json
from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SpeechKids AI"
    app_env: str = "development"
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            raw_value = value.strip()
            if not raw_value:
                return []
            if raw_value.startswith(("[", "{")):
                try:
                    parsed = json.loads(raw_value)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        "CORS_ORIGINS debe ser una lista JSON válida o valores separados por comas."
                    ) from exc
                if not isinstance(parsed, list) or not all(
                    isinstance(item, str) for item in parsed
                ):
                    raise ValueError(
                        "CORS_ORIGINS debe contener una lista de orígenes de texto."
                    )
                values = parsed
            else:
                values = raw_value.split(",")
        elif isinstance(value, (list, tuple)):
            if not all(isinstance(item, str) for item in value):
                raise ValueError(
                    "CORS_ORIGINS debe contener una lista de orígenes de texto."
                )
            values = list(value)
        else:
            # Pydantic convierte ValueError en ValidationError; TypeError no se captura.
            raise ValueError(  # noqa: TRY004
                "CORS_ORIGINS debe ser una lista JSON o valores separados por comas."
            )

        origins: list[str] = []
        for item in values:
            origin = item.strip().rstrip("/")
            if not origin:
                continue
            if origin == "*":
                raise ValueError("CORS_ORIGINS no permite el comodín '*'.")
            origins.append(origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
