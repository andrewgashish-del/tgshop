"""
Хендлеры для работы с корзиной.
ТОЛЬКО InlineKeyboardMarkup.
"""

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from loguru import logger

from app.keyboards.cart import get_cart_keyboard, get_cart_list_keyboard
from app.keyboards.menu import get_main_menu_keyboard
from app.services.cart_service import CartService
from app.services.product_service import ProductService
from app.states.shop_states import CartStates
from app.utils.payment import format_price

router = Router()


@router.message(F.text == "🛒 Корзина")
async def cmd_view_cart(message: Message, cart_service: CartService, state: FSMContext):
    """Просмотр корзины."""
    try:
        await _show_cart(message, cart_service, state)
    except Exception as e:
        logger.error(f"Ошибка при просмотре корзины: {e}")
        await message.answer("⚠️ Ошибка при загрузке корзины.")


@router.callback_query(F.data == "view_cart")
async def cb_view_cart(callback: CallbackQuery, cart_service: CartService, state: FSMContext):
    """Просмотр корзины через callback."""
    try:
        await _show_cart(callback.message, cart_service, state)
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка: {e}")


async def _show_cart(message: Message, cart_service: CartService, state: FSMContext):
    """Отобразить содержимое корзины."""
    cart_items = await cart_service.get_user_cart(message.from_user.id)

    if not cart_items:
        await message.answer(
            text="🛒 <b>Корзина пуста</b>\n\nДобавьте товары из каталога.",
            reply_markup=get_main_menu_keyboard(telegram_id=message.from_user.id),
        )
        return

    text = "🛒 <b>Ваша корзина:</b>\n\n"
    total = 0

    for item in cart_items:
        if item.product:
            item_total = item.product.price * item.quantity
            total += item_total
            text += (
                f"🛍 <b>{item.product.name}</b>\n"
                f"   💰 {format_price(item.product.price)} × {item.quantity} = "
                f"<b>{format_price(item_total)}</b>\n\n"
            )

    text += f"💵 <b>Итого: {format_price(total)}</b>"

    await state.set_state(CartStates.viewing_cart)
    await message.answer(
        text=text,
        reply_markup=get_cart_list_keyboard(has_items=True),
    )


@router.callback_query(F.data.startswith("add_to_cart_"))
async def cb_add_to_cart(callback: CallbackQuery, cart_service: CartService, product_service: ProductService):
    """Добавить товар в корзину."""
    try:
        product_id = int(callback.data.split("_")[3])
        product = await product_service.get_product_by_id(product_id)

        if not product:
            await callback.answer("Товар не найден", show_alert=True)
            return

        await cart_service.add_to_cart(user_id=callback.from_user.id, product_id=product_id, quantity=1)

        await callback.answer(f"✅ {product.name} добавлен!", show_alert=True)

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data.startswith("cart_increase_"))
async def cb_increase_quantity(callback: CallbackQuery, cart_service: CartService, product_service: ProductService):
    """Увеличить количество."""
    try:
        product_id = int(callback.data.split("_")[2])
        cart_item = await cart_service.add_to_cart(user_id=callback.from_user.id, product_id=product_id, quantity=1)
        product = await product_service.get_product_by_id(product_id)

        await callback.message.edit_text(
            text=f"🛍 <b>{product.name}</b>\n\n"
                 f"💰 {format_price(product.price)}\n"
                 f"📦 {cart_item.quantity} шт.\n"
                 f"💵 {format_price(cart_item.total_rubles * 100)}",
            reply_markup=get_cart_keyboard(product_id, cart_item.quantity),
        )
        await callback.answer("➕")

    except Exception as e:
        logger.error(f"Ошибка: {e}")


@router.callback_query(F.data.startswith("cart_decrease_"))
async def cb_decrease_quantity(callback: CallbackQuery, cart_service: CartService, product_service: ProductService):
    """Уменьшить количество."""
    try:
        product_id = int(callback.data.split("_")[2])
        cart_items = await cart_service.get_user_cart(callback.from_user.id)
        cart_item = next((i for i in cart_items if i.product_id == product_id), None)

        if not cart_item:
            await callback.answer("Товар не найден")
            return

        new_quantity = cart_item.quantity - 1

        if new_quantity <= 0:
            await cart_service.remove_from_cart(callback.from_user.id, product_id)
            await callback.answer("🗑 Удалён")
            await _show_cart(callback.message, cart_service, callback.state)
            return

        await cart_service.update_quantity(user_id=callback.from_user.id, product_id=product_id, quantity=new_quantity)

        product = await product_service.get_product_by_id(product_id)
        updated_items = await cart_service.get_user_cart(callback.from_user.id)
        updated = next((i for i in updated_items if i.product_id == product_id), None)

        await callback.message.edit_text(
            text=f"🛍 <b>{product.name}</b>\n\n"
                 f"💰 {format_price(product.price)}\n"
                 f"📦 {updated.quantity} шт.\n"
                 f"💵 {format_price(updated.total_rubles * 100)}",
            reply_markup=get_cart_keyboard(product_id, updated.quantity),
        )
        await callback.answer("➖")

    except Exception as e:
        logger.error(f"Ошибка: {e}")


@router.callback_query(F.data.startswith("cart_remove_"))
async def cb_remove_from_cart(callback: CallbackQuery, cart_service: CartService, product_service: ProductService):
    """Удалить товар из корзины."""
    try:
        product_id = int(callback.data.split("_")[2])
        product = await product_service.get_product_by_id(product_id)
        await cart_service.remove_from_cart(callback.from_user.id, product_id)

        await callback.answer(f"🗑 {product.name} удалён")
        await _show_cart(callback.message, cart_service, callback.state)

    except Exception as e:
        logger.error(f"Ошибка: {e}")


@router.callback_query(F.data == "cart_clear")
async def cb_clear_cart(callback: CallbackQuery, cart_service: CartService):
    """Очистить корзину."""
    try:
        count = await cart_service.clear_cart(callback.from_user.id)
        await callback.answer(f"🗑 Очищено ({count})")

        await callback.message.edit_text(
            text="🛒 <b>Корзина пуста</b>",
            reply_markup=get_main_menu_keyboard(telegram_id=callback.from_user.id),
        )

    except Exception as e:
        logger.error(f"Ошибка: {e}")
