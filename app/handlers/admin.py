"""
Хендлеры для админ-панели.
Все клавиатуры — InlineKeyboardMarkup.
Проверка ADMIN_IDS на каждом шаге.
"""

from aiogram import Router, F
from aiogram.types import (
    CallbackQuery,
    Message,
)
from aiogram.fsm.context import FSMContext
from loguru import logger

from app.config import settings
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
from app.keyboards.menu import get_main_menu_keyboard
from app.services.product_service import ProductService
from app.services.user_service import UserService
from app.services.order_service import OrderService
from app.services.notification_service import NotificationService
from app.states.shop_states import AdminStates, BroadcastStates
from app.models.order import OrderStatus

router = Router()

# Константы пагинации
PRODUCTS_PER_PAGE = 5
ORDERS_PER_PAGE = 10


# ============================================================
# ПРОВЕРКА ПРАВ
# ============================================================

def _check_admin(telegram_id: int) -> bool:
    """Проверяет, является ли пользователь админом."""
    return telegram_id in settings.admin_ids


async def _deny_access(message: Message | None = None, callback: CallbackQuery | None = None):
    """Отказать в доступе."""
    if message:
        await message.answer("⛔ Нет прав администратора.")
    elif callback:
        await callback.answer("⛔ Нет прав администратора", show_alert=True)


# ============================================================
# ВХОД В АДМИНКУ
# ============================================================

@router.message(F.text == "👑 Админка")
@router.message(F.text == "/admin")
async def cmd_admin(message: Message, state: FSMContext):
    """Открыть админ-панель."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    await state.clear()
    await message.answer(
        text="👑 <b>Админ-панель</b>\n\nВыберите действие:",
        reply_markup=get_admin_keyboard(),
    )


@router.callback_query(F.data == "admin_menu")
async def cb_admin_menu(callback: CallbackQuery, state: FSMContext):
    """Вернуться в админ-меню."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    await state.clear()
    await callback.message.edit_text(
        text="👑 <b>Админ-панель</b>\n\nВыберите действие:",
        reply_markup=get_admin_keyboard(),
    )
    await callback.answer()


# ============================================================
# ДОБАВЛЕНИЕ ТОВАРА (FSM)
# ============================================================

@router.callback_query(F.data == "admin_add_product")
async def cb_add_product(callback: CallbackQuery, state: FSMContext):
    """Начать добавление товара."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    await state.set_state(AdminStates.waiting_for_name)
    await callback.message.edit_text(
        text="➕ <b>Новый товар</b>\n\nВведите <b>название</b>:",
    )
    await callback.answer()


@router.message(AdminStates.waiting_for_name)
async def process_product_name(message: Message, state: FSMContext):
    """Название товара."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    await state.update_data(name=message.text.strip())
    await state.set_state(AdminStates.waiting_for_price)

    await message.answer(
        text="💰 Введите <b>цену</b> (например: 1299.90):",
    )


@router.message(AdminStates.waiting_for_price, F.text.regexp(r"^\d+(\.\d{1,2})?$"))
async def process_product_price(message: Message, state: FSMContext):
    """Цена товара."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    price_rubles = float(message.text)
    price_kopeks = int(price_rubles * 100)

    await state.update_data(price=price_kopeks)
    await state.set_state(AdminStates.waiting_for_photo)

    await message.answer(
        text="📸 Отправьте <b>фото</b> товара:\n(или «-» для пропуска)",
    )


@router.message(AdminStates.waiting_for_price)
async def process_product_price_invalid(message: Message):
    """Неверный формат цены."""
    await message.answer("⚠️ Введите число, например: 1299.90")


@router.message(AdminStates.waiting_for_photo, F.photo)
async def process_product_photo(message: Message, state: FSMContext):
    """Фото товара — сохраняем file_id."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    photo_file_id = message.photo[-1].file_id
    await state.update_data(photo_file_id=photo_file_id)
    await state.set_state(AdminStates.waiting_for_description)

    await message.answer(
        text="📝 Введите <b>описание</b>:\n(или «-» для пропуска)",
    )


@router.message(AdminStates.waiting_for_photo, F.text == "-")
async def skip_product_photo(message: Message, state: FSMContext):
    """Пропуск фото."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    await state.update_data(photo_file_id=None)
    await state.set_state(AdminStates.waiting_for_description)

    await message.answer(
        text="📝 Введите <b>описание</b>:\n(или «-» для пропуска)",
    )


@router.message(AdminStates.waiting_for_description)
async def process_product_description(message: Message, state: FSMContext, product_service: ProductService):
    """Описание товара → выбор категории."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    description = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(description=description)

    categories = await product_service.get_all_categories()
    if not categories:
        await message.answer("⚠️ Сначала создайте категорию.\n/cancel для отмены.")
        return

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.row(InlineKeyboardButton(text=cat.name, callback_data=f"admin_category_{cat.id}"))
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="admin_menu"))

    await state.set_state(AdminStates.waiting_for_category)
    await message.answer(
        text="📂 Выберите <b>категорию</b>:",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(AdminStates.waiting_for_category, F.data.startswith("admin_category_"))
async def process_product_category(
    callback: CallbackQuery,
    state: FSMContext,
    product_service: ProductService,
):
    """Создание товара."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        category_id = int(callback.data.split("_")[2])
        data = await state.get_data()

        product = await product_service.create_product(
            category_id=category_id,
            name=data["name"],
            price=data["price"],
            description=data.get("description"),
            image_file_id=data.get("photo_file_id"),
        )

        await state.clear()

        await callback.message.edit_text(
            text=f"✅ <b>Товар создан!</b>\n\n🛍 {product.name}\n💰 {product.price_rubles:.2f}₽",
            reply_markup=get_admin_keyboard(),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка при создании товара: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


# ============================================================
# СПИСОК ТОВАРОВ (с пагинацией)
# ============================================================

@router.callback_query(F.data == "admin_products_list")
async def cb_products_list(callback: CallbackQuery, product_service: ProductService):
    """Список всех товаров с пагинацией."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    await _show_products_page(callback, product_service, page=0)


@router.callback_query(F.data.startswith("admin_products_page_"))
async def cb_products_page(callback: CallbackQuery, product_service: ProductService):
    """Пагинация товаров."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    page = int(callback.data.split("_")[3])
    await _show_products_page(callback, product_service, page=page)


async def _show_products_page(callback: CallbackQuery, product_service: ProductService, page: int):
    """Отобразить страницу товаров."""
    try:
        all_products = await product_service.get_all_products()
        total = len(all_products)
        total_pages = max(1, (total + PRODUCTS_PER_PAGE - 1) // PRODUCTS_PER_PAGE)

        start = page * PRODUCTS_PER_PAGE
        end = start + PRODUCTS_PER_PAGE
        products_page = all_products[start:end]

        if not products_page:
            await callback.message.edit_text(
                text="📦 <b>Товаров пока нет.</b>",
                reply_markup=get_admin_keyboard(),
            )
            return

        await callback.message.edit_text(
            text=f"📦 <b>Товары</b> ({page + 1}/{total_pages})\nВсего: {total}\n\nВыберите товар:",
            reply_markup=get_products_list_keyboard(products_page, page, total_pages),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка при показе товаров: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


# ============================================================
# ДЕТАЛИ ТОВАРА + УДАЛЕНИЕ С ПОДТВЕРЖДЕНИЕМ
# ============================================================

@router.callback_query(F.data.startswith("admin_product_"))
async def cb_product_detail(callback: CallbackQuery, product_service: ProductService):
    """Детали товара."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        product_id = int(callback.data.split("_")[2])
        product = await product_service.get_product_by_id(product_id)

        if not product:
            await callback.answer("Товар не найден", show_alert=True)
            return

        desc = product.description or "Нет описания"
        status = "✅ Активен" if product.is_active else "🚫 Отключён"

        text = (
            f"🛍 <b>{product.name}</b>\n\n"
            f"💰 {product.price_rubles:.2f}₽\n"
            f"📂 Категория: {product.category.name}\n"
            f"📊 {status}\n\n"
            f"📝 {desc}"
        )

        if product.image_file_id:
            await callback.message.answer_photo(
                photo=product.image_file_id,
                caption=text,
                reply_markup=get_admin_product_keyboard(product_id, product.is_active),
            )
            await callback.message.delete()  # Удаляем старое сообщение
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=get_admin_product_keyboard(product_id, product.is_active),
            )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка при показе товара: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("admin_delete_") and ~F.data.startswith("admin_delete_confirm_"))
async def cb_delete_product_ask(callback: CallbackQuery, product_service: ProductService):
    """Запрос подтверждения удаления."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    product_id = int(callback.data.split("_")[2])
    product = await product_service.get_product_by_id(product_id)

    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return

    await callback.message.edit_text(
        text=(
            f"⚠️ <b>Удалить товар?</b>\n\n"
            f"🛍 {product.name}\n"
            f"💰 {product.price_rubles:.2f}₽\n\n"
            f"Это действие нельзя отменить."
        ),
        reply_markup=get_delete_confirm_keyboard(product_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_delete_confirm_"))
async def cb_delete_product_confirm(callback: CallbackQuery, product_service: ProductService):
    """Подтверждённое удаление товара."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        product_id = int(callback.data.split("_")[3])
        success = await product_service.delete_product(product_id)

        if success:
            await callback.message.edit_text(
                text="✅ <b>Товар удалён.</b>",
                reply_markup=get_admin_keyboard(),
            )
        else:
            await callback.answer("Товар не найден", show_alert=True)

    except Exception as e:
        logger.error(f"Ошибка при удалении товара: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("admin_toggle_"))
async def cb_toggle_product(callback: CallbackQuery, product_service: ProductService):
    """Включить/отключить товар."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        product_id = int(callback.data.split("_")[2])
        product = await product_service.get_product_by_id(product_id)

        if not product:
            await callback.answer("Товар не найден", show_alert=True)
            return

        new_status = not product.is_active
        await product_service.update_product(product_id, is_active=new_status)

        status_text = "✅ Активирован" if new_status else "🚫 Деактивирован"
        await callback.answer(status_text)

        # Обновляем детали
        await cb_product_detail(callback, product_service)

    except Exception as e:
        logger.error(f"Ошибка при переключении товара: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


# ============================================================
# ЗАКАЗЫ (с пагинацией)
# ============================================================

@router.message(F.text == "/orders")
@router.callback_query(F.data == "admin_orders")
async def cmd_orders(event: Message | CallbackQuery, order_service: OrderService):
    """Список активных заказов."""
    telegram_id = event.from_user.id
    if not _check_admin(telegram_id):
        await _deny_access(
            message=event if isinstance(event, Message) else None,
            callback=event if isinstance(event, CallbackQuery) else None,
        )
        return

    await _show_orders_page(event, order_service, page=0)


@router.callback_query(F.data.startswith("admin_orders_page_"))
async def cb_orders_page(callback: CallbackQuery, order_service: OrderService):
    """Пагинация заказов."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    page = int(callback.data.split("_")[3])
    await _show_orders_page(callback, order_service, page=page)


async def _show_orders_page(event, order_service: OrderService, page: int):
    """Отобразить страницу заказов."""
    try:
        orders = await order_service.get_orders_by_statuses(
            statuses=[OrderStatus.PENDING, OrderStatus.PAID, OrderStatus.PROCESSING]
        )
        total = len(orders)
        total_pages = max(1, (total + ORDERS_PER_PAGE - 1) // ORDERS_PER_PAGE)

        start = page * ORDERS_PER_PAGE
        end = start + ORDERS_PER_PAGE
        orders_page = orders[start:end]

        if not orders_page:
            text = "📋 <b>Активных заказов нет.</b>"
            kb = get_admin_keyboard()
        else:
            text = f"📋 <b>Заказы</b> ({page + 1}/{total_pages})\nВсего: {total}"
            kb = get_orders_list_keyboard(orders_page, page, total_pages)

        if isinstance(event, Message):
            await event.answer(text, reply_markup=kb)
        else:
            await event.message.edit_text(text, reply_markup=kb)
            await event.answer()

    except Exception as e:
        logger.error(f"Ошибка при показе заказов: {e}")
        if isinstance(event, Message):
            await event.answer("⚠️ Ошибка")
        else:
            await event.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("admin_order_detail_"))
async def cb_order_detail(callback: CallbackQuery, order_service: OrderService):
    """Детали заказа."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        order_id = int(callback.data.split("_")[3])
        order = await order_service.get_order_by_id(order_id)

        if not order:
            await callback.answer("Заказ не найден", show_alert=True)
            return

        user_phone = order.user.phone or "Не указан"
        user_name = order.user.first_name

        items_text = "\n".join([
            f"  • {item.product.name} × {item.quantity}"
            for item in order.items
        ])

        text = (
            f"📦 <b>Заказ #{order.id}</b>\n\n"
            f"👤 {user_name} | 📞 {user_phone}\n"
            f"📊 {order.status.value}\n"
            f"📅 {order.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
            f"🛒 <b>Товары:</b>\n{items_text}\n\n"
            f"💰 <b>Итого:</b> {order.total_rubles:.2f}₽"
        )

        await callback.message.edit_text(
            text=text,
            reply_markup=get_order_detail_keyboard(order_id),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка при показе заказа: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("admin_order_accept_"))
async def cb_order_accept(callback: CallbackQuery, order_service: OrderService):
    """Принять заказ."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        order_id = int(callback.data.split("_")[3])
        order = await order_service.get_order_by_id(order_id)
        if not order:
            await callback.answer("Заказ не найден", show_alert=True)
            return

        new_status = OrderStatus.PROCESSING if order.status == OrderStatus.PAID else OrderStatus.PAID
        await order_service.update_order_status(order_id, new_status)

        # Уведомление клиенту
        from app.database import async_session_factory
        async with async_session_factory() as session:
            notif = NotificationService(callback.message.bot, session)
            await notif.send_message_with_retry(
                telegram_id=order.user.telegram_id,
                text=f"✅ <b>Заказ #{order.id} принят!</b>\nОжидайте обновления."
            )

        await callback.answer("✅ Заказ принят!")
        await cb_order_detail(callback, order_service)

    except Exception as e:
        logger.error(f"Ошибка при принятии заказа: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("admin_order_cancel_"))
async def cb_order_cancel(callback: CallbackQuery, order_service: OrderService):
    """Отменить заказ."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        order_id = int(callback.data.split("_")[3])
        order = await order_service.get_order_by_id(order_id)
        if not order:
            await callback.answer("Заказ не найден", show_alert=True)
            return

        await order_service.update_order_status(order_id, OrderStatus.CANCELLED)

        from app.database import async_session_factory
        async with async_session_factory() as session:
            notif = NotificationService(callback.message.bot, session)
            await notif.send_message_with_retry(
                telegram_id=order.user.telegram_id,
                text=f"❌ <b>Заказ #{order.id} отменён.</b>\nСвяжитесь с поддержкой."
            )

        await callback.answer("❌ Заказ отменён")
        await cb_order_detail(callback, order_service)

    except Exception as e:
        logger.error(f"Ошибка при отмене заказа: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("admin_order_call_"))
async def cb_order_call(callback: CallbackQuery, order_service: OrderService):
    """Показать телефон клиента."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        order_id = int(callback.data.split("_")[3])
        order = await order_service.get_order_by_id(order_id)
        if not order:
            await callback.answer("Заказ не найден", show_alert=True)
            return

        phone = order.user.phone or "Телефон не указан"
        await callback.answer(f"📞 {phone}", show_alert=True)

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


# ============================================================
# РАССЫЛКА
# ============================================================

@router.callback_query(F.data == "admin_broadcast")
async def cb_broadcast(callback: CallbackQuery, state: FSMContext):
    """Начать рассылку."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    await state.set_state(BroadcastStates.waiting_for_message)
    await callback.message.edit_text(
        text=(
            "📢 <b>Рассылка</b>\n\n"
            "Отправьте сообщение для всех пользователей.\n\n"
            "Поддерживается HTML: <b>жирный</b>, <i>курсив</i>, <a href='url'>ссылки</a>\n\n"
            "/cancel для отмены."
        ),
    )
    await callback.answer()


@router.message(BroadcastStates.waiting_for_message)
async def process_broadcast_message(
    message: Message,
    state: FSMContext,
    user_service: UserService,
):
    """Сообщение для рассылки."""
    if not _check_admin(message.from_user.id):
        await _deny_access(message=message)
        return

    broadcast_text = message.html_text or message.text
    await state.update_data(message=broadcast_text)
    await state.set_state(BroadcastStates.confirming_broadcast)

    user_count = await user_service.get_user_count()

    await message.answer(
        text=(
            f"📢 <b>Подтверждение</b>\n\n"
            f"Получателей: <b>{user_count}</b>\n\n"
            f"Сообщение:\n{broadcast_text}\n\n"
            f"Отправить?"
        ),
        reply_markup=get_broadcast_confirm_keyboard(),
    )


@router.callback_query(BroadcastStates.confirming_broadcast, F.data == "broadcast_confirm")
async def cb_confirm_broadcast(
    callback: CallbackQuery,
    state: FSMContext,
    notification_service: NotificationService,
):
    """Подтверждение рассылки."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        data = await state.get_data()
        broadcast_text = data["message"]

        await callback.message.edit_text(text="⏳ <b>Рассылка запущена...</b>")

        stats = await notification_service.broadcast_message(text=broadcast_text)
        await state.clear()

        await callback.message.answer(
            text=(
                f"✅ <b>Готово!</b>\n\n"
                f"📊 Отправлено: {stats['sent']}\n"
                f"❌ Ошибок: {stats['failed']}\n"
                f"🚫 Заблокировано: {stats['blocked']}"
            ),
            reply_markup=get_admin_keyboard(),
        )

    except Exception as e:
        logger.error(f"Ошибка при рассылке: {e}")
        await callback.message.answer("⚠️ Ошибка")


# ============================================================
# СТАТИСТИКА
# ============================================================

@router.callback_query(F.data == "admin_stats")
async def cb_stats(callback: CallbackQuery, order_service: OrderService, user_service: UserService):
    """Статистика."""
    if not _check_admin(callback.from_user.id):
        await _deny_access(callback=callback)
        return

    try:
        user_count = await user_service.get_user_count()
        order_stats = await order_service.get_orders_stats()
        revenue_rubles = order_stats["total_revenue"] / 100.0

        text = (
            f"📊 <b>Статистика</b>\n\n"
            f"👥 Пользователей: <b>{user_count}</b>\n\n"
            f"📦 Заказы:\n"
            f"• Всего: {order_stats['total_orders']}\n"
        )
        for status, count in order_stats["by_status"].items():
            text += f"  - {status}: {count}\n"
        text += f"\n💰 Выручка: <b>{revenue_rubles:.2f}₽</b>"

        await callback.message.edit_text(
            text=text,
            reply_markup=get_admin_keyboard(),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка статистики: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)
