"""
Сервис для работы с корзиной.
"""

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart_item import CartItem
from app.models.product import Product
from app.models.user import User


class CartService:
    """
    Бизнес-логика работы с корзиной.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_to_cart(self, user_id: int, product_id: int, quantity: int = 1) -> CartItem:
        """
        Добавить товар в корзину.
        Если товар уже есть — увеличить количество.
        """
        try:
            # Проверяем, есть ли уже этот товар в корзине
            result = await self.session.execute(
                select(CartItem).where(
                    CartItem.user_id == user_id,
                    CartItem.product_id == product_id,
                )
            )
            cart_item = result.scalar_one_or_none()

            if cart_item:
                # Увеличиваем количество
                cart_item.quantity += quantity
                logger.info(
                    f"Увеличено количество в корзине: {cart_item}"
                )
            else:
                # Создаём новую запись
                cart_item = CartItem(
                    user_id=user_id,
                    product_id=product_id,
                    quantity=quantity,
                )
                self.session.add(cart_item)
                logger.info(f"Добавлено в корзину: {cart_item}")

            await self.session.commit()
            await self.session.refresh(cart_item)

            return cart_item
        except Exception as e:
            logger.error(f"Ошибка при добавлении в корзину: {e}")
            await self.session.rollback()
            raise

    async def get_user_cart(
        self, user_id: int
    ) -> list[CartItem]:
        """
        Получить корзину пользователя с загруженными товарами.
        """
        try:
            result = await self.session.execute(
                select(CartItem)
                .options(selectinload(CartItem.product))
                .where(CartItem.user_id == user_id)
                .order_by(CartItem.created_at.desc())
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении корзины: {e}")
            raise

    async def update_quantity(
        self, user_id: int, product_id: int, quantity: int
    ) -> CartItem | None:
        """
        Обновить количество товара в корзине.
        Если quantity <= 0 — удаляет товар из корзины.
        """
        try:
            if quantity <= 0:
                await self.remove_from_cart(user_id, product_id)
                return None

            result = await self.session.execute(
                select(CartItem).where(
                    CartItem.user_id == user_id,
                    CartItem.product_id == product_id,
                )
            )
            cart_item = result.scalar_one_or_none()

            if not cart_item:
                return None

            cart_item.quantity = quantity
            await self.session.commit()
            await self.session.refresh(cart_item)

            logger.info(f"Обновлено количество в корзине: {cart_item}")
            return cart_item
        except Exception as e:
            logger.error(f"Ошибка при обновлении количества: {e}")
            await self.session.rollback()
            raise

    async def remove_from_cart(self, user_id: int, product_id: int) -> bool:
        """Удалить товар из корзины."""
        try:
            result = await self.session.execute(
                select(CartItem).where(
                    CartItem.user_id == user_id,
                    CartItem.product_id == product_id,
                )
            )
            cart_item = result.scalar_one_or_none()

            if not cart_item:
                return False

            await self.session.delete(cart_item)
            await self.session.commit()

            logger.info(f"Удалено из корзины: user={user_id}, product={product_id}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при удалении из корзины: {e}")
            await self.session.rollback()
            raise

    async def clear_cart(self, user_id: int) -> int:
        """
        Очистить всю корзину пользователя.
        Возвращает количество удалённых товаров.
        """
        try:
            result = await self.session.execute(
                select(CartItem).where(CartItem.user_id == user_id)
            )
            cart_items = list(result.scalars().all())

            count = len(cart_items)
            for item in cart_items:
                await self.session.delete(item)

            await self.session.commit()

            logger.info(f"Очищена корзина для пользователя {user_id} ({count} товаров)")
            return count
        except Exception as e:
            logger.error(f"Ошибка при очистке корзины: {e}")
            await self.session.rollback()
            raise

    async def get_cart_total(self, user_id: int) -> int:
        """
        Посчитать общую сумму корзины в копейках.
        """
        try:
            cart_items = await self.get_user_cart(user_id)
            total = sum(
                item.product.price * item.quantity
                for item in cart_items
                if item.product
            )
            return total
        except Exception as e:
            logger.error(f"Ошибка при подсчёте суммы корзины: {e}")
            raise

    async def get_cart_items_count(self, user_id: int) -> int:
        """Получить количество уникальных товаров в корзине."""
        try:
            cart_items = await self.get_user_cart(user_id)
            return len(cart_items)
        except Exception as e:
            logger.error(f"Ошибка при подсчёте товаров в корзине: {e}")
            raise
