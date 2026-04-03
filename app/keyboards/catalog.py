"""
Клавиатуры для навигации по каталогу.
ТОЛЬКО InlineKeyboardMarkup внутри магазина.
"""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.models.product import Category, Product


def get_categories_keyboard(categories: list[Category]) -> InlineKeyboardMarkup:
    """
    Клавиатура с категориями товаров.
    """
    builder = InlineKeyboardBuilder()

    for category in categories:
        builder.row(
            InlineKeyboardButton(
                text=f"📂 {category.name}",
                callback_data=f"category_{category.id}",
            )
        )

    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu"),
    )

    return builder.as_markup()


def get_products_keyboard(
    products: list[Product], category_id: int, page: int = 0, total_pages: int = 1
) -> InlineKeyboardMarkup:
    """
    Клавиатура со списком товаров в категории с пагинацией.
    """
    builder = InlineKeyboardBuilder()

    for product in products:
        price_display = product.price_rubles
        builder.row(
            InlineKeyboardButton(
                text=f"🛍 {product.name} — {price_display:.2f}₽",
                callback_data=f"product_{product.id}",
            )
        )

    # Пагинация
    if total_pages > 1:
        nav_row = []
        if page > 0:
            nav_row.append(
                InlineKeyboardButton(text="⬅️", callback_data=f"products_page_{category_id}_{page - 1}")
            )
        nav_row.append(
            InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="no_action")
        )
        if page + 1 < total_pages:
            nav_row.append(
                InlineKeyboardButton(text="➡️", callback_data=f"products_page_{category_id}_{page + 1}")
            )
        builder.row(*nav_row)

    builder.row(
        InlineKeyboardButton(text="🔙 К категориям", callback_data="back_to_categories"),
    )

    return builder.as_markup()


def get_product_detail_keyboard(product_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура для детального просмотра товара.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="🛒 В корзину", callback_data=f"add_to_cart_{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 К товарам", callback_data="back_to_products"),
    )

    return builder.as_markup()
