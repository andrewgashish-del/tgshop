"""
Клавиатура главного меню.
Единственное место где используется ReplyKeyboardMarkup — по ТЗ разрешено.
"""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from app.config import settings


def get_main_menu_keyboard(telegram_id: int | None = None) -> ReplyKeyboardMarkup:
    """
    Главное меню бота.
    Кнопка «👑 Админка» видна только пользователям из ADMIN_IDS.
    """
    keyboard_rows = [
        [
            KeyboardButton(text="📦 Каталог"),
            KeyboardButton(text="🛒 Корзина"),
        ],
        [
            KeyboardButton(text="📋 Мои заказы"),
            KeyboardButton(text="❓ Помощь"),
        ],
    ]

    # Кнопка админки — только для ADMIN_IDS
    if telegram_id and telegram_id in settings.admin_ids:
        keyboard_rows.append([
            KeyboardButton(text="👑 Админка"),
        ])

    keyboard = ReplyKeyboardMarkup(
        keyboard=keyboard_rows,
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выберите действие:",
    )
    return keyboard
