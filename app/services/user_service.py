"""
Сервис для работы с пользователями.
"""

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User


class UserService:
    """
    Бизнес-логика работы с пользователями.
    Инкапсулирует CRUD операции и валидацию.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_user(
        self, telegram_id: int, first_name: str, username: str | None = None
    ) -> User:
        """
        Получает пользователя по telegram_id или создаёт нового.
        Используется при первом взаимодействии с ботом.
        """
        try:
            # Ищем существующего пользователя
            result = await self.session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = result.scalar_one_or_none()

            if user:
                return user

            # Создаём нового пользователя
            user = User(
                telegram_id=telegram_id,
                first_name=first_name,
                username=username,
                is_admin=telegram_id in settings.admin_ids,  # Автоматически ставим флаг админа
            )
            self.session.add(user)
            await self.session.commit()
            await self.session.refresh(user)

            logger.info(f"Создан новый пользователь: {user}")
            return user

        except Exception as e:
            logger.error(f"Ошибка при создании пользователя: {e}")
            await self.session.rollback()
            raise

    async def update_user_phone(self, telegram_id: int, phone: str) -> User | None:
        """Обновить номер телефона пользователя."""
        try:
            user = await self.get_user_by_telegram_id(telegram_id)
            if not user:
                return None

            user.phone = phone
            await self.session.commit()
            await self.session.refresh(user)

            logger.info(f"Обновлён телефон для пользователя {telegram_id}: {phone}")
            return user
        except Exception as e:
            logger.error(f"Ошибка при обновлении телефона: {e}")
            await self.session.rollback()
            raise

    async def get_all_admins(self) -> list[User]:
        """Получить всех пользователей-админов (для уведомлений)."""
        try:
            result = await self.session.execute(
                select(User).where(User.telegram_id.in_(settings.admin_ids))
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении админов: {e}")
            raise

    async def get_user_by_telegram_id(self, telegram_id: int) -> User | None:
        """Получить пользователя по Telegram ID."""
        try:
            result = await self.session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Ошибка при получении пользователя: {e}")
            raise

    async def get_all_users(self) -> list[User]:
        """Получить всех пользователей (для рассылки)."""
        try:
            result = await self.session.execute(select(User))
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении всех пользователей: {e}")
            raise

    async def get_user_count(self) -> int:
        """Получить общее количество пользователей."""
        try:
            from sqlalchemy import func

            result = await self.session.execute(select(func.count(User.id)))
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"Ошибка при подсчёте пользователей: {e}")
            raise
