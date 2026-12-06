"""Конфигурация приложения. Все секреты читаются из окружения / .env."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Обязательные поля (без значений по умолчанию): если их нет в окружении,
    # pydantic-settings упадёт с понятной ValidationError на старте.
    database_url: str
    jwt_secret: str
    password_pepper: str

    jwt_algorithm: str = "HS256"
    access_token_ttl_min: int = 60
    password_min_length: int = 12
    environment: str = "development"
    app_name: str = "Vault"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
