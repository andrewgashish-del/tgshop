"""
Импорт всех клавиатур.
"""

from app.keyboards.menu import get_main_menu_keyboard
from app.keyboards.catalog import get_categories_keyboard, get_products_keyboard, get_product_detail_keyboard
from app.keyboards.cart import get_cart_keyboard, get_cart_list_keyboard
from app.keyboards.admin import (
    get_admin_keyboard,
    get_products_list_keyboard,
    get_product_detail_keyboard as get_admin_product_keyboard,
    get_delete_confirm_keyboard,
    get_orders_list_keyboard,
    get_order_detail_keyboard,
    get_broadcast_keyboard,
    get_broadcast_confirm_keyboard,
)

__all__ = [
    "get_main_menu_keyboard",
    "get_categories_keyboard",
    "get_products_keyboard",
    "get_product_detail_keyboard",
    "get_cart_keyboard",
    "get_cart_list_keyboard",
    "get_admin_keyboard",
    "get_products_list_keyboard",
    "get_admin_product_keyboard",
    "get_delete_confirm_keyboard",
    "get_orders_list_keyboard",
    "get_order_detail_keyboard",
    "get_broadcast_keyboard",
    "get_broadcast_confirm_keyboard",
]
