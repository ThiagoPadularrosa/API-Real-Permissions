from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic import PostgresDsn, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"

class Settings(BaseSettings):
    # Database (change AnyUrl to PostgresDsn if strictly using Postgres)
    database_url: PostgresDsn

    # Session / Auth
    session_secret_key: SecretStr = Field(min_length=32)
    session_cookie_name: str = "session_id"
    session_cookie_secure: bool = True
    session_cookie_httponly: bool = True
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    session_max_age: int = Field(default=60 * 60 * 24 * 7, gt=0)  # 7 days in seconds

    # Application
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_debug: bool = False
    app_env: str = "development"

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "console"] = "json"

    model_config = SettingsConfigDict(
        env_file=ENV_PATH,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_cookie_security(self) -> "Settings":
        # Browsers reject SameSite=None cookies unless Secure=True
        if self.session_cookie_samesite == "none" and not self.session_cookie_secure:
            raise ValueError(
                "SESSION_COOKIE_SECURE must be True when SESSION_COOKIE_SAMESITE is 'none'"
            )
        return self




@lru_cache
def get_settings() -> Settings:
    return Settings() # type: ignore[call-arg]

