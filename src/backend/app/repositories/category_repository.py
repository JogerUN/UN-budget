"""repo.categories — categorías de gasto de cada usuario (REQ-01, BR-04, BR-05).

Contrato del equipo: docs/contracts/repositories.md, sección ``repo.categories``.
Lo usan BudgetRegister, AddCategory, ModifyCategory y RemoveCategory.
No se instancia directamente: se usa como ``FinancialRegistryRepository(session).categories``.

Sin delete (regla 4): RemoveCategory pone is_active = False y llama a repo.save(category).
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, CategoryType
from app.repositories.db_errors import storage_errors


class CategoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, category_id: UUID, user_id: UUID) -> Category | None:
        """Categoría del usuario, activa o no: los gastos y presupuestos viejos la siguen mostrando.

        None si no existe o es de otro usuario (reglas 2 y 5).
        """
        stmt = select(Category).where(Category.id == category_id, Category.user_id == user_id)
        with storage_errors("Category"):
            return self._session.scalars(stmt).one_or_none()

    def get_by_name(self, user_id: UUID, name: str) -> Category | None:
        """Categoría ACTIVA del usuario con ese nombre exacto (BR-04).

        Mismo criterio que el índice UNIQUE (user_id, name) WHERE is_active:
        nunca hay más de una.
        """
        stmt = select(Category).where(
            Category.user_id == user_id,
            Category.name == name,
            Category.is_active,
        )
        with storage_errors("Category"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(
        self,
        user_id: UUID,
        *,
        category_type: CategoryType | None = None,
        only_active: bool = True,
    ) -> list[Category]:
        """Respalda BudgetRegister.get_categories(user_id). Ordenado por nombre."""
        stmt = select(Category).where(Category.user_id == user_id)
        if category_type is not None:
            stmt = stmt.where(Category.type == category_type)
        if only_active:
            stmt = stmt.where(Category.is_active)
        stmt = stmt.order_by(Category.name, Category.id)
        with storage_errors("Category"):
            return list(self._session.scalars(stmt))
        