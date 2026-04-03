"""
FSM (Finite State Machine) состояния для многошаговых процессов.
"""

from aiogram.fsm.state import State, StatesGroup


class CatalogStates(StatesGroup):
    """Состояния для навигации по каталогу."""

    viewing_categories = State()  # Просмотр категорий
    viewing_products = State()  # Просмотр товаров в категории
    viewing_product_detail = State()  # Детальный просмотр товара


class CartStates(StatesGroup):
    """Состояния для работы с корзиной."""

    viewing_cart = State()  # Просмотр корзины
    editing_quantity = State()  # Изменение количества


class CheckoutStates(StatesGroup):
    """Состояния для оформления заказа."""

    shipping_info = State()  # Ввод информации о доставке
    confirm_order = State()  # Подтверждение заказа
    payment = State()  # Оплата


class AdminStates(StatesGroup):
    """Состояния для админ-панели."""

    adding_product = State()  # Режим добавления товара
    waiting_for_name = State()  # Ожидание названия товара
    waiting_for_price = State()  # Ожидание цены
    waiting_for_photo = State()  # Ожидание изображения
    waiting_for_description = State()  # Ожидание описания
    waiting_for_category = State()  # Ожидание категории
    editing_product = State()  # Редактирование товара


class BroadcastStates(StatesGroup):
    """Состояния для рассылки."""

    waiting_for_message = State()  # Ожидание сообщения для рассылки
    confirming_broadcast = State()  # Подтверждение рассылки


class HelpStates(StatesGroup):
    """Состояния для раздела помощи."""

    viewing_help = State()
