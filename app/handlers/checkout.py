"""
Хендлеры для оформления заказа.
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from loguru import logger

from app.keyboards.menu import get_main_menu_keyboard
from app.services.cart_service import CartService
from app.services.order_service import OrderService
from app.services.notification_service import NotificationService
from app.services.user_service import UserService
from app.states.shop_states import CheckoutStates
from app.utils.payment import format_price
from app.config import settings

router = Router()


@router.callback_query(F.data == "checkout")
async def cb_checkout(callback: CallbackQuery, cart_service: CartService, state: FSMContext):
    """Начать оформление заказа."""
    try:
        cart_total = await cart_service.get_cart_total(callback.from_user.id)

        if cart_total == 0:
            await callback.answer("Корзина пуста!", show_alert=True)
            return

        await state.set_state(CheckoutStates.shipping_info)

        text = (
            f"📋 <b>Оформление заказа</b>\n\n"
            f"💵 Сумма: <b>{format_price(cart_total)}</b>\n\n"
            f"Введите информацию о доставке:\n"
            f"• Адрес\n"
            f"• Телефон\n"
            f"• Комментарий\n\n"
            f"/cancel для отмены."
        )

        await callback.message.edit_text(text=text)
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.message(CheckoutStates.shipping_info)
async def process_shipping_info(
    message: Message,
    state: FSMContext,
    order_service: OrderService,
    cart_service: CartService,
    notification_service: NotificationService,
):
    """Обработка информации о доставке."""
    try:
        shipping_info = message.text
        await state.update_data(shipping_info=shipping_info)
        await state.set_state(CheckoutStates.confirm_order)

        cart_total = await cart_service.get_cart_total(message.from_user.id)

        text = (
            f"✅ <b>Подтверждение</b>\n\n"
            f"🚚 Доставка: {shipping_info}\n"
            f"💰 Сумма: <b>{format_price(cart_total)}</b>\n\n"
            f"Всё верно?"
        )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Да", callback_data="confirm_order_yes"),
                    InlineKeyboardButton(text="❌ Нет", callback_data="confirm_order_no"),
                ]
            ]
        )

        await message.answer(text=text, reply_markup=keyboard)

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("⚠️ Ошибка.")


@router.callback_query(F.data == "confirm_order_yes")
async def cb_confirm_order(
    callback: CallbackQuery,
    state: FSMContext,
    order_service: OrderService,
    cart_service: CartService,
    notification_service: NotificationService,
    user_service: UserService,
):
    """Подтверждение заказа."""
    try:
        data = await state.get_data()
        shipping_info = data.get("shipping_info")

        order = await order_service.create_order_from_cart(
            user_id=callback.from_user.id,
            shipping_info=shipping_info,
        )

        if not order:
            await callback.answer("Корзина пуста!", show_alert=True)
            return

        await state.set_state(CheckoutStates.payment)

        # Уведомление пользователю
        await notification_service.notify_order_created(
            telegram_id=callback.from_user.id,
            order_id=order.id,
            total_rubles=order.total_rubles,
        )

        # Уведомление админам
        from app.database import async_session_factory
        async with async_session_factory() as session:
            admin_user_service = UserService(session)
            admins = await admin_user_service.get_all_admins()

            admin_text = (
                f"🔔 <b>Новый заказ #{order.id}!</b>\n\n"
                f"👤 {callback.from_user.first_name}\n"
                f"💰 {order.total_rubles:.2f}₽\n"
                f"📊 Ожидает оплаты\n\n"
                f"/orders для управления."
            )

            for admin in admins:
                await notification_service.send_message_with_retry(
                    telegram_id=admin.telegram_id,
                    text=admin_text,
                )

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="💳 Оплатить", callback_data=f"pay_order_{order.id}")],
                [InlineKeyboardButton(text="📋 Мои заказы", callback_data="view_orders")],
            ]
        )

        await callback.message.edit_text(
            text=(
                f"🎉 <b>Заказ #{order.id} создан!</b>\n\n"
                f"💰 <b>{format_price(order.total_amount)}</b>\n"
                f"📊 Ожидает оплаты"
            ),
            reply_markup=keyboard,
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data == "confirm_order_no")
async def cb_cancel_order(callback: CallbackQuery, state: FSMContext):
    """Отмена оформления."""
    try:
        await state.clear()

        await callback.message.edit_text(
            text="❌ Отменено.",
            reply_markup=get_main_menu_keyboard(telegram_id=callback.from_user.id),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")


@router.callback_query(F.data == "view_orders")
async def cb_view_orders(callback: CallbackQuery, order_service: OrderService, state: FSMContext):
    """История заказов."""
    try:
        await state.clear()
        orders = await order_service.get_user_orders(callback.from_user.id)

        if not orders:
            await callback.message.edit_text(
                text="📋 <b>Заказов пока нет.</b>",
                reply_markup=get_main_menu_keyboard(telegram_id=callback.from_user.id),
            )
            await callback.answer()
            return

        text = "📋 <b>Ваши заказы:</b>\n\n"

        for order in orders[:10]:
            status_emoji = {
                "pending": "⏳", "paid": "💳", "processing": "⚙️",
                "shipped": "🚚", "completed": "✅", "cancelled": "❌",
            }.get(order.status.value, "📦")

            text += (
                f"{status_emoji} <b>#{order.id}</b>\n"
                f"   💰 {order.total_rubles:.2f}₽ | {order.status.value}\n"
                f"   📅 {order.created_at.strftime('%d.%m.%Y')}\n\n"
            )

        await callback.message.edit_text(
            text=text,
            reply_markup=get_main_menu_keyboard(telegram_id=callback.from_user.id),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")
