"""
Настройки приложения. Читаются из переменных окружения / .env-файла.
pydantic-settings автоматически валидирует типы.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Все настройки сервиса в одном месте."""

    # JWT — для подписи токенов наших пользователей (не WB!).
    secret_key: str = "dev-secret-change-me"
    access_token_expire_hours: int = 24
    jwt_algorithm: str = "HS256"

    # БД. По умолчанию SQLite, файл создастся автоматически.
    database_url: str = f"sqlite:///{ROOT}/data/wb_api.db"

    # Ставка налога по умолчанию (если в запросе не указана своя).
    default_tax_rate: float = 0.08

    # pydantic-settings: читать .env, игнорировать неизвестные переменные.
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# Singleton-настройки. Импортируется во всех модулях.
settings = Settings()
