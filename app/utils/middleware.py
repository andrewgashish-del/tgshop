"""
Middleware для проверки прав администратора.
"""

from aiogram.dispatcher.middlewares.base import BaseMiddleware
from aiogram.types import CallbackQuery, Message
from loguru import logger

from app.config import settings


class AdminMiddleware(BaseMiddleware):
    """
    Middleware для ограничения доступа к админ-панели.
    Проверяет telegram_id пользователя against ADMIN_IDS из конфига.
    """

    async def __call__(self, handler, event, data):
        """
        Проверяет, является ли пользователь администратором.
        Работает с Message и CallbackQuery.
        """
        # Извлекаем telegram_id из события
        telegram_id = None
        if isinstance(event, Message):
            telegram_id = event.from_user.id
        elif isinstance(event, CallbackQuery):
            telegram_id = event.from_user.id

        # Проверяем права по списку ADMIN_IDS
        if telegram_id and telegram_id in settings.admin_ids:
            # Пользователь — админ, пропускаем
            return await handler(event, data)

        # Логируем попытку доступа
        if telegram_id:
            logger.warning(
                f"Попытка доступа к админ-панели от пользователя {telegram_id}"
            )

        # Отказываем в доступе
        if isinstance(event, Message):
            await event.answer("⛔ У вас нет прав администратора.")
        elif isinstance(event, CallbackQuery):
            await event.answer("⛔ Нет прав администратора", show_alert=True)

        return None
