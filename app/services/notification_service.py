"""
Сервис для уведомлений и рассылок.
"""

import asyncio

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.user_service import UserService


class NotificationService:
    """
    Сервис отправки уведомлений пользователям.
    Поддерживает рассылку с обработкой ошибок и задержек.
    """

    def __init__(self, bot: Bot, session: AsyncSession):
        self.bot = bot
        self.session = session
        self.user_service = UserService(session)

    async def send_message_with_retry(
        self,
        telegram_id: int,
        text: str,
        max_retries: int = 3,
        parse_mode: str = "HTML",
    ) -> bool:
        """
        Отправить сообщение с повторными попытками.
        Обрабатывает rate limiting и блокировки бота.
        """
        for attempt in range(max_retries):
            try:
                await self.bot.send_message(
                    chat_id=telegram_id,
                    text=text,
                    parse_mode=parse_mode,
                )
                return True
            except TelegramForbiddenError:
                logger.warning(
                    f"Бот заблокирован пользователем {telegram_id}"
                )
                return False
            except TelegramRetryAfter as e:
                # Rate limit — ждём указанное время
                wait_time = e.retry_after
                logger.warning(
                    f"Rate limit для пользователя {telegram_id}. "
                    f"Ждём {wait_time} секунд..."
                )
                await asyncio.sleep(wait_time)
            except Exception as e:
                logger.error(
                    f"Ошибка при отправке сообщения пользователю {telegram_id}: {e}"
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)  # Короткая пауза перед повтором

        logger.error(
            f"Не удалось отправить сообщение пользователю {telegram_id} "
            f"после {max_retries} попыток"
        )
        return False

    async def broadcast_message(
        self,
        text: str,
        user_ids: list[int] | None = None,
        parse_mode: str = "HTML",
        delay: float = 0.5,  # Задержка между сообщениями (защита от rate limit)
    ) -> dict:
        """
        Массовая рассылка всем пользователям.
        Возвращает статистику: {sent: int, failed: int, blocked: int}.
        """
        stats = {"sent": 0, "failed": 0, "blocked": 0, "total": 0}

        # Если не указаны конкретные пользователи — берём всех
        if user_ids is None:
            users = await self.user_service.get_all_users()
            user_ids = [user.telegram_id for user in users]

        stats["total"] = len(user_ids)
        logger.info(f"Начата рассылка для {len(user_ids)} пользователей")

        for telegram_id in user_ids:
            success = await self.send_message_with_retry(
                telegram_id=telegram_id,
                text=text,
                parse_mode=parse_mode,
            )

            if success:
                stats["sent"] += 1
            else:
                # Проверяем, заблокирован ли бот
                try:
                    chat = await self.bot.get_chat(telegram_id)
                    stats["failed"] += 1
                except TelegramForbiddenError:
                    stats["blocked"] += 1
                except Exception:
                    stats["failed"] += 1

            # Задержка между сообщениями
            await asyncio.sleep(delay)

        logger.info(f"Рассылка завершена: {stats}")
        return stats

    async def notify_order_created(
        self, telegram_id: int, order_id: int, total_rubles: float
    ):
        """Уведомление о создании заказа."""
        text = (
            f"✅ <b>Заказ #{order_id} создан!</b>\n\n"
            f"💰 Сумма: <code>{total_rubles:.2f}₽</code>\n\n"
            f"Перейдите к оплате для завершения заказа."
        )
        await self.send_message_with_retry(telegram_id, text)

    async def notify_order_paid(
        self, telegram_id: int, order_id: int, total_rubles: float
    ):
        """Уведомление об успешной оплате."""
        text = (
            f"💳 <b>Оплата прошла успешно!</b>\n\n"
            f"📦 Заказ #{order_id} оплачен\n"
            f"💰 Сумма: <code>{total_rubles:.2f}₽</code>\n\n"
            f"Спасибо за покупку! 🎉"
        )
        await self.send_message_with_retry(telegram_id, text)
