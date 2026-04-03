"""
Конфигурация приложения через pydantic-settings.
Все секреты загружаются из переменных окружения (.env файла).
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Настройки приложения с валидацией типов.
    Pydantic автоматически читает переменные из окружения.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # Игнорируем неизвестные переменные
    )

    # Telegram Bot
    bot_token: str = Field(..., description="Токен бота от @BotFather")
    admin_ids: list[int] = Field(
        default_factory=list,
        description="Список Telegram ID администраторов (через запятую)",
    )

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v) -> list[int]:
        """
        Парсит ADMIN_IDS из строки вида '123,456,789' в список int.
        Поддерживает как строку, так и уже список.
        """
        if isinstance(v, str):
            # Разделяем по запятым, убираем пробелы, фильтруем пустые
            ids = [x.strip() for x in v.split(",") if x.strip()]
            return [int(x) for x in ids]
        if isinstance(v, list):
            return v
        return []

    @property
    def is_admin(self) -> callable:
        """
        Возвращает функцию для проверки, является ли пользователь админом.
        Использование: if settings.is_admin(user_id): ...
        """
        return lambda user_id: user_id in self.admin_ids

    # PostgreSQL
    postgres_user: str = Field(..., description="Пользователь PostgreSQL")
    postgres_password: str = Field(..., description="Пароль PostgreSQL")
    postgres_db: str = Field(..., description="Имя базы данных")
    postgres_host: str = Field(default="localhost", description="Хост PostgreSQL")
    postgres_port: int = Field(default=5432, description="Порт PostgreSQL")

    # Redis
    redis_host: str = Field(default="localhost", description="Хост Redis")
    redis_port: int = Field(default=6379, description="Порт Redis")
    redis_db: int = Field(default=0, description="Номер БД Redis")
    redis_password: str = Field(default="", description="Пароль Redis (для Upstash)")
    redis_url_custom: str = Field(default="", description="Полный URL Redis (приоритет)")

    # Telegram Payments
    payment_provider_token: str = Field(
        default="", description="Токен провайдера оплаты"
    )

    # Логирование
    log_level: str = Field(default="INFO", description="Уровень логирования")
    log_file: str = Field(default="logs/bot.log", description="Путь к файлу логов")

    @property
    def database_url(self) -> str:
        """Формирует async URL для SQLAlchemy."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def redis_url(self) -> str:
        """Формирует URL для Redis."""
        # Если есть кастомный URL (например от Upstash), используем его
        if self.redis_url_custom:
            return self.redis_url_custom
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"


# Singleton паттерн — один экземпляр настроек на всё приложение
settings = Settings()
