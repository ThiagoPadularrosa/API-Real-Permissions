from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
  # Required variables (raises ValidationError if missing)
  database_url: str
  api_key: SecretStr  # Masks the value when printed or logged

  # Optional variables with default values
  debug: bool = False
  max_retries: int = 3

  # Configuration behavior
  model_config = SettingsConfigDict(
      env_file=".env", env_file_encoding="utf-8", extra="ignore"
  )


# Instantiate once and import across your app
settings = Settings()
