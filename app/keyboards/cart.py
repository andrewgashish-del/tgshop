"""
Клавиатуры для управления корзиной.
ТОЛЬКО InlineKeyboardMarkup.
"""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_cart_keyboard(product_id: int, quantity: int) -> InlineKeyboardMarkup:
    """
    Клавиатура для управления количеством товара в корзине.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="➖", callback_data=f"cart_decrease_{product_id}"),
        InlineKeyboardButton(text=f"{quantity} шт.", callback_data="no_action"),
        InlineKeyboardButton(text="➕", callback_data=f"cart_increase_{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🗑 Удалить", callback_data=f"cart_remove_{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="📋 Оформить", callback_data="checkout"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 К корзине", callback_data="view_cart"),
    )

    return builder.as_markup()


def get_cart_list_keyboard(has_items: bool = True) -> InlineKeyboardMarkup:
    """
    Клавиатура для списка корзины.
    """
    builder = InlineKeyboardBuilder()

    if has_items:
        builder.row(
            InlineKeyboardButton(text="📋 Оформить", callback_data="checkout"),
        )
        builder.row(
            InlineKeyboardButton(text="🗑 Очистить", callback_data="cart_clear"),
        )

    builder.row(
        InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu"),
    )

    return builder.as_markup()
