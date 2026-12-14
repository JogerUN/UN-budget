"""Category service (Budget Management / BudgetRegister — BR-04, BR-05, REQ-11)."""
from __future__ import annotations

from uuid import UUID

from app.models import Category, CategoryType
from app.repositories.financial_registry_repository import FinancialRegistryRepository

DEFAULT_CATEGORIES: tuple[tuple[str, CategoryType], ...] = (
    ("Alimentación", CategoryType.NEED),
    ("Vivienda", CategoryType.NEED),
    ("Transporte", CategoryType.NEED),
    ("Salud", CategoryType.NEED),
    ("Entretenimiento", CategoryType.WANT),
    ("Ahorro e Inversión", CategoryType.SAVING_DEBT),
)


def seed_default_categories(repo: FinancialRegistryRepository, user_id: UUID) -> list[Category]:
    """Copy default categories for a newly created user (is_custom=False, BR-04)."""
    existing = {cat.name for cat in repo.categories.list_by_user(user_id, only_active=False)}
    to_create = [
        Category(
            user_id=user_id,
            name=name,
            type=cat_type,
            is_custom=False,
            is_active=True,
        )
        for name, cat_type in DEFAULT_CATEGORIES
        if name not in existing
    ]
    if not to_create:
        return []
    return repo.save_all(to_create)


class CategoryService:
    def __init__(self, repo: FinancialRegistryRepository) -> None:
        self.repo = repo

    def list_categories(
        self,
        user_id: UUID,
        *,
        category_type: str | None = None,
        only_active: bool = True,
    ) -> list[Category]:
        parsed_type = CategoryType(category_type) if category_type is not None else None
        return self.repo.categories.list_by_user(
            user_id,
            category_type=parsed_type,
            only_active=only_active,
        )

    def create_category(
        self,
        user_id: UUID,
        *,
        name: str,
        category_type: str,
    ) -> Category:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Category name cannot be empty")
        category = Category(
            user_id=user_id,
            name=clean_name,
            type=CategoryType(category_type),
            is_custom=True,
            is_active=True,
        )
        return self.repo.save(category)

    def update_category(
        self,
        category_id: UUID,
        user_id: UUID,
        *,
        name: str | None = None,
        category_type: str | None = None,
    ) -> Category | None:
        category = self.repo.categories.get_by_id(category_id, user_id)
        if category is None:
            return None
        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValueError("Category name cannot be empty")
            category.name = clean_name
        if category_type is not None:
            category.type = CategoryType(category_type)
        return self.repo.save(category)

    def deactivate_category(self, category_id: UUID, user_id: UUID) -> Category | None:
        category = self.repo.categories.get_by_id(category_id, user_id)
        if category is None:
            return None
        if not category.is_custom:
            raise ValueError("Cannot delete default category")
        category.is_active = False
        return self.repo.save(category)
