"""Runtime configuration loaded from the environment."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HARBORLINE_",
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )

    env: str = "development"
    secret_key: str = "dev-insecure-change-me"
    database_url: str = "sqlite:///./harborline.db"
    redis_url: str = "redis://localhost:6379/0"
    storage_dir: Path = Path("./storage")
    cors_origins: str = "http://localhost:3000"
    jwt_expire_minutes: int = 720
    run_jobs_inline: bool = True

    seed_email: str = "analyst@harborline.local"
    seed_password: str = "harborline"
    seed_name: str = "HarborLine Analyst"

    api_v1_prefix: str = "/api/v1"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_dir = Path(settings.storage_dir)
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    (settings.storage_dir / "datasets").mkdir(exist_ok=True)
    (settings.storage_dir / "models").mkdir(exist_ok=True)
    return settings
