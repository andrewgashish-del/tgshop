"""
Хендлеры для онлайн-оплаты через Telegram Payments.
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, PreCheckoutQuery, Message, LabeledPrice
from aiogram.fsm.context import FSMContext
from loguru import logger

from app.config import settings
from app.keyboards.menu import get_main_menu_keyboard
from app.services.order_service import OrderService
from app.services.notification_service import NotificationService
from app.states.shop_states import CheckoutStates
from app.utils.payment import format_price, validate_payment

router = Router()


@router.callback_query(F.data.startswith("pay_order_"))
async def cb_pay_order(callback: CallbackQuery, order_service: OrderService, state: FSMContext):
    """Инициировать оплату."""
    try:
        order_id = int(callback.data.split("_")[2])
        order = await order_service.get_order_by_id(order_id)

        if not order:
            await callback.answer("Заказ не найден", show_alert=True)
            return

        if order.status.value != "pending":
            await callback.answer("Заказ уже оплачен или отменён", show_alert=True)
            return

        await state.update_data(order_id=order_id)

        invoice_data = {
            "title": f"Заказ #{order.id}",
            "description": f"Оплата заказа в Telegram Shop",
            "prices": [LabeledPrice(label="Заказ", amount=order.total_amount)],
            "currency": "RUB",
            "provider_token": settings.payment_provider_token,
            "payload": f"order_{order.id}",
            "start_parameter": f"pay_{order.id}",
        }

        await callback.message.answer_invoice(**invoice_data)
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.pre_checkout_query()
async def on_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    """Проверка перед оплатой."""
    try:
        await pre_checkout_query.answer(ok=True)
    except Exception as e:
        logger.error(f"Ошибка проверки: {e}")
        await pre_checkout_query.answer(ok=False, error_message="Ошибка проверки")


@router.message(F.successful_payment)
async def on_successful_payment(
    message: Message,
    state: FSMContext,
    order_service: OrderService,
    notification_service: NotificationService,
):
    """Обработка успешной оплаты."""
    try:
        payment = message.successful_payment
        order_id = int(payment.invoice_payload.split("_")[1])
        order = await order_service.get_order_by_id(order_id)

        if not order:
            await message.answer("⚠️ Заказ не найден. Обратитесь в поддержку.")
            return

        if not validate_payment(order.total_amount, payment.total_amount):
            logger.error(f"Несоответствие суммы: заказ #{order_id}")
            await message.answer("⚠️ Ошибка суммы. Обратитесь в поддержку.")
            return

        await order_service.update_order_status(order_id, "paid")
        await order_service.set_payment_info(order_id, payment.telegram_payment_charge_id)

        await state.clear()

        await notification_service.notify_order_paid(
            telegram_id=message.from_user.id,
            order_id=order.id,
            total_rubles=order.total_rubles,
        )

        await message.answer(
            text=(
                f"🎉 <b>Оплата прошла!</b>\n\n"
                f"💳 Заказ #{order.id} оплачен\n"
                f"💰 <b>{format_price(payment.total_amount)}</b>\n\n"
                f"Спасибо за покупку! 🛍️"
            ),
            reply_markup=get_main_menu_keyboard(telegram_id=message.from_user.id),
        )

        logger.info(f"Заказ #{order_id} оплачен")

    except Exception as e:
        logger.error(f"Ошибка оплаты: {e}")
        await message.answer("⚠️ Ошибка при обработке платежа.")
