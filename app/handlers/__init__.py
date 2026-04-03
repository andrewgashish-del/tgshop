"""
Импорт всех хендлеров для регистрации в боте.
"""

from app.handlers.start import router as start_router
from app.handlers.catalog import router as catalog_router
from app.handlers.cart import router as cart_router
from app.handlers.checkout import router as checkout_router
from app.handlers.payment import router as payment_router
from app.handlers.admin import router as admin_router

__all__ = [
    "start_router",
    "catalog_router",
    "cart_router",
    "checkout_router",
    "payment_router",
    "admin_router",
]
