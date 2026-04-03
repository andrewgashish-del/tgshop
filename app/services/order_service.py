"""
Сервис для работы с заказами.
"""

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart_item import CartItem
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product


class OrderService:
    """
    Бизнес-логика работы с заказами.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_order_from_cart(
        self,
        user_id: int,
        shipping_info: str | None = None,
    ) -> Order | None:
        """
        Создать заказ из корзины пользователя.
        Переносит все товары из корзины в заказ.
        """
        try:
            # Получаем корзину пользователя
            cart_result = await self.session.execute(
                select(CartItem)
                .options(selectinload(CartItem.product))
                .where(CartItem.user_id == user_id)
            )
            cart_items = list(cart_result.scalars().all())

            if not cart_items:
                logger.warning(f"Попытка создать заказ с пустой корзиной: user={user_id}")
                return None

            # Считаем общую сумму
            total_amount = sum(
                item.product.price * item.quantity for item in cart_items if item.product
            )

            # Создаём заказ
            order = Order(
                user_id=user_id,
                total_amount=total_amount,
                status=OrderStatus.PENDING,
                shipping_info=shipping_info,
            )
            self.session.add(order)
            await self.session.flush()  # Получаем ID заказа

            # Переносим товары из корзины в заказ
            for cart_item in cart_items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=cart_item.product_id,
                    quantity=cart_item.quantity,
                    price_at_purchase=cart_item.product.price,
                )
                self.session.add(order_item)

            # Очищаем корзину
            for cart_item in cart_items:
                await self.session.delete(cart_item)

            await self.session.commit()
            await self.session.refresh(order)

            logger.info(f"Создан заказ: {order}")
            return order
        except Exception as e:
            logger.error(f"Ошибка при создании заказа: {e}")
            await self.session.rollback()
            raise

    async def get_order_by_id(self, order_id: int) -> Order | None:
        """Получить заказ по ID с элементами и товарами."""
        try:
            result = await self.session.execute(
                select(Order)
                .options(
                    selectinload(Order.items).selectinload(OrderItem.product)
                )
                .where(Order.id == order_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Ошибка при получении заказа: {e}")
            raise

    async def get_user_orders(self, user_id: int) -> list[Order]:
        """Получить все заказы пользователя."""
        try:
            result = await self.session.execute(
                select(Order)
                .options(
                    selectinload(Order.items).selectinload(OrderItem.product)
                )
                .where(Order.user_id == user_id)
                .order_by(Order.created_at.desc())
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении заказов пользователя: {e}")
            raise

    async def get_orders_by_statuses(
        self, statuses: list[OrderStatus], limit: int = 50
    ) -> list[Order]:
        """
        Получить заказы по статусам (для админки).
        Загружает пользователя и товары.
        """
        try:
            result = await self.session.execute(
                select(Order)
                .options(
                    selectinload(Order.items).selectinload(OrderItem.product),
                    selectinload(Order.user),
                )
                .where(Order.status.in_(statuses))
                .order_by(Order.created_at.desc())
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении заказов по статусам: {e}")
            raise

    async def update_order_status(
        self, order_id: int, status: OrderStatus
    ) -> Order | None:
        """Обновить статус заказа."""
        try:
            order = await self.get_order_by_id(order_id)
            if not order:
                return None

            order.status = status
            await self.session.commit()
            await self.session.refresh(order)

            logger.info(f"Обновлён статус заказа #{order_id}: {status.value}")
            return order
        except Exception as e:
            logger.error(f"Ошибка при обновлении статуса заказа: {e}")
            await self.session.rollback()
            raise

    async def set_payment_info(
        self, order_id: int, telegram_payment_charge_id: str
    ) -> Order | None:
        """Сохранить информацию об оплате."""
        try:
            order = await self.get_order_by_id(order_id)
            if not order:
                return None

            order.telegram_payment_charge_id = telegram_payment_charge_id
            await self.session.commit()
            await self.session.refresh(order)

            logger.info(f"Сохранена информация об оплате для заказа #{order_id}")
            return order
        except Exception as e:
            logger.error(f"Ошибка при сохранении оплаты: {e}")
            await self.session.rollback()
            raise

    async def get_all_orders(self, limit: int = 50) -> list[Order]:
        """Получить все заказы (для админки)."""
        try:
            result = await self.session.execute(
                select(Order)
                .options(
                    selectinload(Order.items).selectinload(OrderItem.product)
                )
                .order_by(Order.created_at.desc())
                .limit(limit)
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении всех заказов: {e}")
            raise

    async def get_orders_stats(self) -> dict:
        """Получить статистику по заказам."""
        try:
            from sqlalchemy import func

            # Общее количество
            total_result = await self.session.execute(
                select(func.count(Order.id))
            )
            total = total_result.scalar() or 0

            # По статусам
            status_result = await self.session.execute(
                select(Order.status, func.count(Order.id))
                .group_by(Order.status)
            )
            status_counts = dict(status_result.all())

            # Общая выручка
            revenue_result = await self.session.execute(
                select(func.sum(Order.total_amount)).where(
                    Order.status.in_([
                        OrderStatus.PAID,
                        OrderStatus.PROCESSING,
                        OrderStatus.SHIPPED,
                        OrderStatus.COMPLETED,
                    ])
                )
            )
            revenue = revenue_result.scalar() or 0

            return {
                "total_orders": total,
                "by_status": {status.value: count for status, count in status_counts.items()},
                "total_revenue": revenue,
            }
        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            raise
