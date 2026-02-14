from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Core API
    core_api_base_url: str = "https://api.toolchecker.example.com"
    core_api_key: str = "dummy_key"

    # Mock mode
    mock_mode: bool = True

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"

    # Request configuration
    request_timeout: int = 30
    max_retries: int = 2
    retry_backoff_factor: float = 2.0

    # Security
    max_query_log_length: int = 200


settings = Settings()
