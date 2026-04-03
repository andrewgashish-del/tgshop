"""
Сервис для работы с товарами и категориями.
"""

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Category, Product


class ProductService:
    """
    Бизнес-логика работы с товарами.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # === Категории ===

    async def get_all_categories(self) -> list[Category]:
        """Получить все категории."""
        try:
            result = await self.session.execute(select(Category).order_by(Category.name))
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении категорий: {e}")
            raise

    async def create_category(self, name: str, description: str | None = None) -> Category:
        """Создать новую категорию."""
        try:
            category = Category(name=name, description=description)
            self.session.add(category)
            await self.session.commit()
            await self.session.refresh(category)

            logger.info(f"Создана категория: {category}")
            return category
        except Exception as e:
            logger.error(f"Ошибка при создании категории: {e}")
            await self.session.rollback()
            raise

    # === Товары ===

    async def get_products_by_category(
        self, category_id: int, limit: int = 5, offset: int = 0
    ) -> tuple[list[Product], int]:
        """
        Получить товары по категории с пагинацией.
        Возвращает (товары, общее_количество).
        """
        try:
            # Общее количество
            count_result = await self.session.execute(
                select(func.count(Product.id)).where(
                    Product.category_id == category_id, Product.is_active == True
                )
            )
            total = count_result.scalar() or 0

            # Товары с пагинацией
            products_result = await self.session.execute(
                select(Product)
                .where(Product.category_id == category_id, Product.is_active == True)
                .order_by(Product.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            products = list(products_result.scalars().all())

            return products, total
        except Exception as e:
            logger.error(f"Ошибка при получении товаров: {e}")
            raise

    async def get_product_by_id(self, product_id: int) -> Product | None:
        """Получить товар по ID."""
        try:
            result = await self.session.execute(
                select(Product).where(Product.id == product_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Ошибка при получении товара: {e}")
            raise

    async def create_product(
        self,
        category_id: int,
        name: str,
        price: int,
        description: str | None = None,
        image_file_id: str | None = None,
    ) -> Product:
        """Создать новый товар."""
        try:
            product = Product(
                category_id=category_id,
                name=name,
                description=description,
                price=price,  # Цена в копейках
                image_file_id=image_file_id,
            )
            self.session.add(product)
            await self.session.commit()
            await self.session.refresh(product)

            logger.info(f"Создан товар: {product}")
            return product
        except Exception as e:
            logger.error(f"Ошибка при создании товара: {e}")
            await self.session.rollback()
            raise

    async def update_product(
        self,
        product_id: int,
        name: str | None = None,
        price: int | None = None,
        description: str | None = None,
        category_id: int | None = None,
        image_file_id: str | None = None,
        is_active: bool | None = None,
    ) -> Product | None:
        """Обновить данные товара."""
        try:
            product = await self.get_product_by_id(product_id)
            if not product:
                return None

            if name is not None:
                product.name = name
            if price is not None:
                product.price = price
            if description is not None:
                product.description = description
            if category_id is not None:
                product.category_id = category_id
            if image_file_id is not None:
                product.image_file_id = image_file_id
            if is_active is not None:
                product.is_active = is_active

            await self.session.commit()
            await self.session.refresh(product)

            logger.info(f"Обновлён товар: {product}")
            return product
        except Exception as e:
            logger.error(f"Ошибка при обновлении товара: {e}")
            await self.session.rollback()
            raise

    async def delete_product(self, product_id: int) -> bool:
        """Удалить товар (физическое удаление)."""
        try:
            product = await self.get_product_by_id(product_id)
            if not product:
                return False

            await self.session.delete(product)
            await self.session.commit()

            logger.info(f"Удалён товар: {product}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при удалении товара: {e}")
            await self.session.rollback()
            raise

    async def get_all_products(self) -> list[Product]:
        """Получить все товары (для админки)."""
        try:
            result = await self.session.execute(
                select(Product).order_by(Product.created_at.desc())
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Ошибка при получении всех товаров: {e}")
            raise
