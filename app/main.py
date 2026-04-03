"""
Точка входа Telegram бота.
Инициализация бота, регистрация хендлеров, запуск polling.
"""

import asyncio
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.fsm.strategy import FSMStrategy
from loguru import logger

from app.config import settings
from app.database import init_db, close_db
from app.handlers import (
    start_router,
    catalog_router,
    cart_router,
    checkout_router,
    payment_router,
    admin_router,
)
from app.services import (
    UserService,
    ProductService,
    CartService,
    OrderService,
    NotificationService,
)


def setup_logging():
    """
    Настройка логирования через Loguru.
    Вывод в консоль и файл с ротацией.
    """
    logger.remove()

    # Консольный вывод
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True,
    )

    # Файловый вывод с ротацией
    logger.add(
        settings.log_file,
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        encoding="utf-8",
    )


def create_dispatcher() -> Dispatcher:
    """
    Создаёт и настраивает Dispatcher.
    Регистрирует все хендлеры.
    """
    redis_storage = RedisStorage.from_url(settings.redis_url)
    dp = Dispatcher(storage=redis_storage, fsm_strategy=FSMStrategy.USER_IN_CHAT)

    # Регистрируем все роутеры
    dp.include_router(start_router)
    dp.include_router(catalog_router)
    dp.include_router(cart_router)
    dp.include_router(checkout_router)
    dp.include_router(payment_router)
    dp.include_router(admin_router)

    return dp


async def main():
    """Основная функция запуска бота."""
    setup_logging()
    logger.info("=== Запуск Telegram Bot Shop ===")

    # Создаём бота
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    # Инициализируем БД
    await init_db()
    logger.info("База данных инициализирована")

    # Создаём диспетчер
    dp = create_dispatcher()

    # Outer middleware для предоставления сервисов всем хендлерам
    from app.database import async_session_factory

    @dp.message.outer_middleware()
    @dp.callback_query.outer_middleware()
    async def services_middleware(handler, event, data):
        """
        Outer middleware для инжекции сервисов в хендлеры.
        Создаёт сессию БД и сервисы для каждого события.
        """
        async with async_session_factory() as session:
            data["user_service"] = UserService(session)
            data["product_service"] = ProductService(session)
            data["cart_service"] = CartService(session)
            data["order_service"] = OrderService(session)
            data["notification_service"] = NotificationService(bot, session)

            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception as e:
                await session.rollback()
                raise

    # Запускаем polling
    logger.info("Бот запущен в режиме polling")
    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("Остановка по Ctrl+C")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
    finally:
        await bot.session.close()
        await close_db()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.critical(f"Бот упал: {e}", exc_info=True)
