"""
Утилиты для работы с Telegram Payments.
"""

from aiogram.types import LabeledPrice
from loguru import logger

from app.config import settings


def create_invoice(
    title: str,
    description: str,
    amount: int,  # В копейках
    currency: str = "RUB",
) -> dict:
    """
    Создаёт параметры для инвойса Telegram Payments.

    Args:
        title: Название товара
        description: Описание
        amount: Сумма в копейках (1₽ = 100 копеек)
        currency: Валюта (по умолчанию RUB)

    Returns:
        Словарь с параметрами для send_invoice
    """
    if not settings.payment_provider_token:
        logger.warning("Токен провайдера оплаты не настроен!")

    return {
        "title": title,
        "description": description,
        "prices": [LabeledPrice(label=title, amount=amount)],
        "currency": currency,
        "provider_token": settings.payment_provider_token,
        "payload": f"order_payment",  # Произвольные данные
    }


def validate_payment(total_amount: int, received_amount: int) -> bool:
    """
    Проверяет корректность суммы оплаты.
    Сравнивает ожидаемую и полученную суммы.

    Args:
        total_amount: Ожидаемая сумма в копейках
        received_amount: Полученная сумма в копейках

    Returns:
        True если суммы совпадают
    """
    is_valid = total_amount == received_amount

    if not is_valid:
        logger.error(
            f"Несоответствие суммы оплаты: "
            f"ожидалось {total_amount}, получено {received_amount}"
        )

    return is_valid


def format_price(price_kopeks: int) -> str:
    """
    Форматирует цену из копеек в читаемый вид.

    Args:
        price_kopeks: Цена в копейках

    Returns:
        Строка с форматированной ценой (например, "1 299.90₽")
    """
    rubles = price_kopeks / 100.0
    return f"{rubles:,.2f}₽".replace(",", " ")
