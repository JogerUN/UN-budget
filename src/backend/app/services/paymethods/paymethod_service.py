"""Payment method service (Account & Payment Method Manager — REQ-05, REQ-11)."""
from __future__ import annotations

from uuid import UUID

from app.models import PayMethod, PayMethodType
from app.repositories.financial_registry_repository import FinancialRegistryRepository

DEFAULT_PAYMETHODS: tuple[tuple[str, PayMethodType], ...] = (
    ("Efectivo", PayMethodType.CASH),
    ("Nequi", PayMethodType.DIGITAL_WALLET),
    ("Cuenta Bancaria", PayMethodType.BANK),
)


def seed_default_paymethods(repo: FinancialRegistryRepository, user_id: UUID) -> list[PayMethod]:
    """Create starter payment methods for the dev user if none exist."""
    existing = {pm.name for pm in repo.paymethods.list_by_user(user_id, only_active=False)}
    to_create = [
        PayMethod(
            user_id=user_id,
            name=name,
            type=pm_type,
            is_active=True,
        )
        for name, pm_type in DEFAULT_PAYMETHODS
        if name not in existing
    ]
    if not to_create:
        return []
    return repo.save_all(to_create)


class PayMethodService:
    def __init__(self, repo: FinancialRegistryRepository) -> None:
        self.repo = repo

    def list_paymethods(
        self,
        user_id: UUID,
        *,
        paymethod_type: str | None = None,
        only_active: bool = True,
    ) -> list[PayMethod]:
        parsed_type = PayMethodType(paymethod_type) if paymethod_type is not None else None
        return self.repo.paymethods.list_by_user(
            user_id,
            only_active=only_active,
            paymethod_type=parsed_type,
        )

    def create_paymethod(
        self,
        user_id: UUID,
        *,
        name: str,
        paymethod_type: str,
    ) -> PayMethod:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Payment method name cannot be empty")
        paymethod = PayMethod(
            user_id=user_id,
            name=clean_name,
            type=PayMethodType(paymethod_type),
            is_active=True,
        )
        return self.repo.save(paymethod)

    def update_paymethod(
        self,
        paymethod_id: UUID,
        user_id: UUID,
        *,
        name: str | None = None,
        paymethod_type: str | None = None,
        is_active: bool | None = None,
    ) -> PayMethod | None:
        paymethod = self.repo.paymethods.get_by_id(paymethod_id, user_id)
        if paymethod is None:
            return None
        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValueError("Payment method name cannot be empty")
            paymethod.name = clean_name
        if paymethod_type is not None:
            paymethod.type = PayMethodType(paymethod_type)
        if is_active is not None:
            paymethod.is_active = is_active
        return self.repo.save(paymethod)

    def deactivate_paymethod(self, paymethod_id: UUID, user_id: UUID) -> PayMethod | None:
        paymethod = self.repo.paymethods.get_by_id(paymethod_id, user_id)
        if paymethod is None:
            return None
        paymethod.is_active = False
        return self.repo.save(paymethod)
