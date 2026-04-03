"""
Модели заказа и элементов заказа.
"""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrderStatus(PyEnum):
    """Статусы заказа."""

    PENDING = "pending"  # Ожидает оплаты
    PAID = "paid"  # Оплачен
    PROCESSING = "processing"  # В обработке
    SHIPPED = "shipped"  # Отправлен
    COMPLETED = "completed"  # Завершён
    CANCELLED = "cancelled"  # Отменён


class Order(Base):
    """
    Таблица заказов.
    """

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    total_amount: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )  # Сумма в копейках
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False
    )
    telegram_payment_charge_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )  # ID платежа Telegram
    shipping_info: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Связи
    user: Mapped["User"] = relationship(  # type: ignore[name-defined]
        "User", back_populates="orders", lazy="selectin"
    )
    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", lazy="selectin", cascade="all, delete-orphan"
    )

    @property
    def total_rubles(self) -> float:
        """Конвертирует копейки в рубли."""
        return self.total_amount / 100.0

    def __repr__(self) -> str:
        return f"<Order #{self.id} - {self.status.value} ({self.total_rubles}₽)>"


class OrderItem(Base):
    """
    Элементы заказа (позиции).
    """

    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("orders.id"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    price_at_purchase: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )  # Фиксируем цену на момент покупки

    # Связи
    order: Mapped["Order"] = relationship(
        "Order", back_populates="items", lazy="selectin"
    )
    product: Mapped["Product"] = relationship(
        "Product", back_populates="order_items", lazy="selectin"
    )

    @property
    def total_rubles(self) -> float:
        """Стоимость позиции."""
        return (self.price_at_purchase * self.quantity) / 100.0

    def __repr__(self) -> str:
        return f"<OrderItem {self.product_id} x{self.quantity}>"
