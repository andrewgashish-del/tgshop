"""
Импорт всех сервисов.
"""

from app.services.user_service import UserService
from app.services.product_service import ProductService
from app.services.cart_service import CartService
from app.services.order_service import OrderService
from app.services.notification_service import NotificationService

__all__ = [
    "UserService",
    "ProductService",
    "CartService",
    "OrderService",
    "NotificationService",
]
