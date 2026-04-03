"""
Хендлеры для каталога товаров.
Внутри магазина — только InlineKeyboardMarkup.
"""

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from loguru import logger

from app.keyboards.catalog import (
    get_categories_keyboard,
    get_product_detail_keyboard,
    get_products_keyboard,
)
from app.keyboards.menu import get_main_menu_keyboard
from app.services.product_service import ProductService
from app.states.shop_states import CatalogStates
from app.utils.payment import format_price

router = Router()

PRODUCTS_PER_PAGE = 5


@router.message(F.text == "📦 Каталог")
async def cmd_catalog(message: Message, product_service: ProductService, state: FSMContext):
    """Открыть каталог — показать категории."""
    try:
        categories = await product_service.get_all_categories()

        if not categories:
            await message.answer("📭 Каталог пока пуст.\nЗагляните позже!")
            return

        await state.set_state(CatalogStates.viewing_categories)
        await message.answer(
            text="📂 <b>Выберите категорию:</b>",
            reply_markup=get_categories_keyboard(categories),
        )

    except Exception as e:
        logger.error(f"Ошибка при открытии каталога: {e}")
        await message.answer("⚠️ Ошибка при загрузке каталога.")


@router.callback_query(CatalogStates.viewing_categories, F.data.startswith("category_"))
async def cb_category(callback: CallbackQuery, product_service: ProductService, state: FSMContext):
    """Выбор категории — показать товары."""
    try:
        category_id = int(callback.data.split("_")[1])
        await state.update_data(category_id=category_id, page=0)
        await state.set_state(CatalogStates.viewing_products)

        await _show_products_page(callback, product_service, state, category_id, 0)

    except Exception as e:
        logger.error(f"Ошибка при выборе категории: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(CatalogStates.viewing_products, F.data.startswith("products_page_"))
async def cb_products_page(callback: CallbackQuery, product_service: ProductService, state: FSMContext):
    """Пагинация товаров."""
    try:
        parts = callback.data.split("_")
        category_id = int(parts[2])
        page = int(parts[3])

        await state.update_data(category_id=category_id, page=page)
        await _show_products_page(callback, product_service, state, category_id, page)

    except Exception as e:
        logger.error(f"Ошибка при пагинации: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


async def _show_products_page(callback: CallbackQuery, product_service: ProductService, state: FSMContext, category_id: int, page: int):
    """Отобразить страницу товаров."""
    products, total = await product_service.get_products_by_category(
        category_id=category_id,
        limit=PRODUCTS_PER_PAGE,
        offset=page * PRODUCTS_PER_PAGE,
    )

    if not products:
        await callback.message.edit_text("📭 В этой категории пока нет товаров.")
        return

    total_pages = max(1, (total + PRODUCTS_PER_PAGE - 1) // PRODUCTS_PER_PAGE)

    text = (
        f"📦 <b>Товары</b> (стр. {page + 1}/{total_pages})\n"
        f"Всего: {total}\n\n"
        f"Выберите товар:"
    )

    await callback.message.edit_text(
        text=text,
        reply_markup=get_products_keyboard(products, category_id, page, total_pages),
    )
    await callback.answer()


@router.callback_query(CatalogStates.viewing_products, F.data.startswith("product_"))
async def cb_product(callback: CallbackQuery, product_service: ProductService, state: FSMContext):
    """Детальный просмотр товара."""
    try:
        product_id = int(callback.data.split("_")[1])
        product = await product_service.get_product_by_id(product_id)

        if not product:
            await callback.answer("Товар не найден", show_alert=True)
            return

        await state.update_data(product_id=product_id)
        await state.set_state(CatalogStates.viewing_product_detail)

        description = product.description or "Описание отсутствует"
        text = (
            f"🛍 <b>{product.name}</b>\n\n"
            f"📝 {description}\n\n"
            f"💰 <b>Цена: {format_price(product.price)}</b>"
        )

        if product.image_file_id:
            await callback.message.answer_photo(
                photo=product.image_file_id,
                caption=text,
                reply_markup=get_product_detail_keyboard(product_id),
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=get_product_detail_keyboard(product_id),
            )

        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка при просмотре товара: {e}")
        await callback.answer("⚠️ Ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_categories")
async def cb_back_to_categories(callback: CallbackQuery, product_service: ProductService, state: FSMContext):
    """Назад к категориям."""
    try:
        await state.set_state(CatalogStates.viewing_categories)
        categories = await product_service.get_all_categories()

        await callback.message.edit_text(
            text="📂 <b>Выберите категорию:</b>",
            reply_markup=get_categories_keyboard(categories),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")


@router.callback_query(F.data == "back_to_products")
async def cb_back_to_products(callback: CallbackQuery, product_service: ProductService, state: FSMContext):
    """Назад к списку товаров."""
    try:
        await state.set_state(CatalogStates.viewing_products)
        data = await state.get_data()
        category_id = data.get("category_id", 1)
        page = data.get("page", 0)

        await _show_products_page(callback, product_service, state, category_id, page)

    except Exception as e:
        logger.error(f"Ошибка: {e}")


@router.callback_query(F.data == "back_to_menu")
async def cb_back_to_menu(callback: CallbackQuery, state: FSMContext):
    """Вернуться в главное меню."""
    try:
        await state.clear()
        await callback.message.edit_text(
            text="🏠 <b>Главное меню</b>",
            reply_markup=get_main_menu_keyboard(telegram_id=callback.from_user.id),
        )
        await callback.answer()

    except Exception as e:
        logger.error(f"Ошибка: {e}")
