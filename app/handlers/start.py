"""
Хендлер для команды /start и главного меню.
"""

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from loguru import logger

from app.keyboards.menu import get_main_menu_keyboard
from app.services.user_service import UserService

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, user_service: UserService):
    """
    Обработчик команды /start.
    Приветствует пользователя и регистрирует в БД.
    """
    try:
        # Регистрируем пользователя
        user = await user_service.get_or_create_user(
            telegram_id=message.from_user.id,
            first_name=message.from_user.first_name or "Пользователь",
            username=message.from_user.username,
        )

        # Формируем приветственное сообщение
        welcome_text = (
            f"👋 <b>Добро пожаловать, {user.first_name}!</b>\n\n"
            f"🛍️ <b>Telegram Shop</b> — ваш магазин в мессенджере\n\n"
            f"📦 <b>Каталог</b> — просмотр товаров по категориям\n"
            f"🛒 <b>Корзина</b> — управление выбранными товарами\n"
            f"📋 <b>Мои заказы</b> — история покупок\n\n"
            f"Используйте меню ниже для навигации 👇"
        )

        # Отправляем с главной клавиатурой (показываем админку только админам)
        await message.answer(
            text=welcome_text,
            reply_markup=get_main_menu_keyboard(telegram_id=message.from_user.id),
        )

        logger.info(f"Пользователь {user.telegram_id} запустил бота")

    except Exception as e:
        logger.error(f"Ошибка в обработчике /start: {e}")
        await message.answer(
            "⚠️ Произошла ошибка. Попробуйте ещё раз позже."
        )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help."""
    help_text = (
        "📖 <b>Справка по боту</b>\n\n"
        "<b>Доступные команды:</b>\n"
        "/start — Запустить бота\n"
        "/help — Показать эту справку\n"
        "/cancel — Отменить текущую операцию\n\n"
        "<b>Или используйте меню:</b>\n"
        "📦 Каталог — просмотр товаров\n"
        "🛒 Корзина — управление заказами\n"
        "📋 Мои заказы — история покупок"
    )
    await message.answer(help_text)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    """Отмена текущего состояния."""
    current_state = await state.get_state()
    if current_state:
        await state.clear()
        logger.info(f"Состояние сброшено для пользователя {message.from_user.id}")
        await message.answer("✅ Операция отменена. Используйте меню для навигации.")
    else:
        await message.answer("Нет активной операции.")
