"""
Асинхронное подключение к PostgreSQL через SQLAlchemy 2.0.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


# Создаём async engine для подключения к БД
engine = create_async_engine(
    settings.database_url,
    echo=False,  # Включить для отладки SQL-запросов
    pool_size=10,  # Максимум соединений в пуле
    max_overflow=20,  # Дополнительные соединения при пиковой нагрузке
    pool_timeout=30,  # Таймаут ожидания соединения
    pool_recycle=3600,  # Пересоздание соединений через час
)

# Фабрика сессий — каждая сессия это отдельная транзакция
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Не сбрасывать атрибуты после commit
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей SQLAlchemy."""

    pass


async def get_async_session() -> AsyncSession:
    """
    Генератор для получения сессии.
    Используется в зависимостях (DI) и контекстных менеджерах.
    """
    async with async_session_factory() as session:
        yield session


async def init_db():
    """Создание всех таблиц при первом запуске (для разработки)."""
    async with engine.begin() as conn:
        # Импорт моделей необходим для создания таблиц
        import app.models  # noqa: F401

        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Закрытие соединений с БД."""
    await engine.dispose()
