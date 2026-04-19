from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_debug: bool = False
    log_level: str = "INFO"

    data_dir: str = "./data"
    database_url: str = "sqlite+aiosqlite:///./data/app.db"

    llm_provider: str = "openai_compatible"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"

    max_file_mb: int = 100
    max_files_per_batch: int = 10
    user_convert_per_minute: int = 5
    cleanup_retention_days: int = 30
    download_token_ttl_hours: int = 24

    # Security / runtime controls
    cors_allow_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
        ]
    )
    cors_allow_methods: list[str] = Field(default_factory=lambda: ["GET", "POST", "DELETE", "OPTIONS"])
    cors_allow_headers: list[str] = Field(default_factory=lambda: ["*"])
    cors_allow_credentials: bool = False
    api_key: str = ""
    allow_legacy_path_download: bool = False

    def data_path(self) -> Path:
        return Path(self.data_dir).resolve()


settings = Settings()

