"""
Клавиатуры для админ-панели.
ТОЛЬКО InlineKeyboardMarkup — согласно требованиям UI/UX.
"""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_admin_keyboard() -> InlineKeyboardMarkup:
    """
    Главное меню администратора.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="➕ Добавить товар", callback_data="admin_add_product"),
    )
    builder.row(
        InlineKeyboardButton(text="📦 Товары", callback_data="admin_products_list"),
    )
    builder.row(
        InlineKeyboardButton(text="📋 Заказы", callback_data="admin_orders"),
    )
    builder.row(
        InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast"),
    )
    builder.row(
        InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 В меню", callback_data="back_to_menu"),
    )

    return builder.as_markup()


def get_products_list_keyboard(
    products: list,
    page: int = 0,
    total_pages: int = 1,
) -> InlineKeyboardMarkup:
    """
    Клавиатура со списком товаров (админка) с пагинацией.
    """
    builder = InlineKeyboardBuilder()

    for product in products:
        status_emoji = "✅" if product.is_active else "🚫"
        builder.row(
            InlineKeyboardButton(
                text=f"{status_emoji} {product.name} — {product.price_rubles:.2f}₽",
                callback_data=f"admin_product_{product.id}",
            )
        )

    # Пагинация
    if total_pages > 1:
        nav_row = []
        if page > 0:
            nav_row.append(
                InlineKeyboardButton(text="⬅️", callback_data=f"admin_products_page_{page - 1}")
            )
        nav_row.append(
            InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="no_action")
        )
        if page + 1 < total_pages:
            nav_row.append(
                InlineKeyboardButton(text="➡️", callback_data=f"admin_products_page_{page + 1}")
            )
        builder.row(*nav_row)

    builder.row(
        InlineKeyboardButton(text="➕ Добавить", callback_data="admin_add_product"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_menu"),
    )

    return builder.as_markup()


def get_product_detail_keyboard(product_id: int, is_active: bool = True) -> InlineKeyboardMarkup:
    """
    Клавиатура для управления конкретным товаром.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="✏️ Изменить", callback_data=f"admin_edit_{product_id}"),
    )
    toggle_text = "🚫 Выключить" if is_active else "✅ Включить"
    builder.row(
        InlineKeyboardButton(text=toggle_text, callback_data=f"admin_toggle_{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🗑 Удалить", callback_data=f"admin_delete_{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 К товарам", callback_data="admin_products_list"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 В меню", callback_data="admin_menu"),
    )

    return builder.as_markup()


def get_delete_confirm_keyboard(product_id: int) -> InlineKeyboardMarkup:
    """
    Подтверждение удаления товара — Да/Нет.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"admin_delete_confirm_{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="❌ Нет, отмена", callback_data=f"admin_product_{product_id}"),
    )

    return builder.as_markup()


def get_orders_list_keyboard(
    orders: list,
    page: int = 0,
    total_pages: int = 1,
) -> InlineKeyboardMarkup:
    """
    Клавиатура со списком заказов (админка) с пагинацией.
    """
    builder = InlineKeyboardBuilder()

    for order in orders:
        status_emoji = {
            "pending": "⏳",
            "paid": "💳",
            "processing": "⚙️",
            "shipped": "🚚",
            "completed": "✅",
            "cancelled": "❌",
        }.get(order.status.value, "📦")

        builder.row(
            InlineKeyboardButton(
                text=f"{status_emoji} #{order.id} — {order.total_rubles:.2f}₽",
                callback_data=f"admin_order_detail_{order.id}",
            )
        )

    # Пагинация
    if total_pages > 1:
        nav_row = []
        if page > 0:
            nav_row.append(
                InlineKeyboardButton(text="⬅️", callback_data=f"admin_orders_page_{page - 1}")
            )
        nav_row.append(
            InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="no_action")
        )
        if page + 1 < total_pages:
            nav_row.append(
                InlineKeyboardButton(text="➡️", callback_data=f"admin_orders_page_{page + 1}")
            )
        builder.row(*nav_row)

    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_menu"),
    )

    return builder.as_markup()


def get_order_detail_keyboard(order_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура для управления заказом — принять/отменить/позвонить.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="✅ Принять", callback_data=f"admin_order_accept_{order_id}"),
        InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_order_cancel_{order_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="📞 Позвонить", callback_data=f"admin_order_call_{order_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 К заказам", callback_data="admin_orders"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 В меню", callback_data="admin_menu"),
    )

    return builder.as_markup()


def get_broadcast_keyboard() -> InlineKeyboardMarkup:
    """
    Клавиатура для управления рассылкой.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="📢 Начать рассылку", callback_data="broadcast_start"),
    )
    builder.row(
        InlineKeyboardButton(text="📊 Статус", callback_data="broadcast_status"),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_menu"),
    )

    return builder.as_markup()


def get_broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    """
    Подтверждение рассылки — Да/Нет.
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="✅ Да, отправить", callback_data="broadcast_confirm"),
    )
    builder.row(
        InlineKeyboardButton(text="❌ Нет, отмена", callback_data="admin_menu"),
    )

    return builder.as_markup()
