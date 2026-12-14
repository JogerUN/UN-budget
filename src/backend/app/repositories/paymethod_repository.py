"""repo.paymethods — each user's payment methods: bank accounts, cash, digital wallets.

Team contract: docs/contracts/repositories.md, section ``repo.paymethods``.
Used by the Account & Payment Method Manager, RegisterExpense and ModifyExpense.
Not instantiated directly: use it as ``FinancialRegistryRepository(session).paymethods``.

No delete (contract rule 4): a payment method is deactivated with is_active = False
and repo.save(paymethod), so past expenses keep their paymethod_id (02, section 5, REQ-11).
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PayMethod, PayMethodType
from app.repositories.db_errors import storage_errors


class PayMethodRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, paymethod_id: UUID, user_id: UUID) -> PayMethod | None:
        """Return the user's payment method, active or not, or None.

        Backs validate_paymethod(user_id, paymethod_id) of the Account & Payment
        Method Manager, which RegisterExpense calls (Deliverable 01, section 2.2).

        Rules:
            - Need-01 / contract rule 5: filtered by user_id, so an expense can
              never point to another user's account.
            - Contract rule 2: None when not found.
            - Includes inactive methods: they are never physically deleted and old
              expenses keep showing them. Rejecting an inactive one is the caller's
              decision (RegisterExpense, Deliverable 01, section 3.4 step 3).
        """
        stmt = select(PayMethod).where(
            PayMethod.id == paymethod_id, PayMethod.user_id == user_id
        )
        with storage_errors("PayMethod"):
            return self._session.scalars(stmt).one_or_none()

    def get_by_name(self, user_id: UUID, name: str) -> PayMethod | None:
        """Return the user's payment method with exactly that name, active or not, or None.

        Used before creating a payment method, to tell the user the name is taken.

        Rules:
            - UNIQUE (user_id, name) covers inactive methods too (it is not a
              partial index, unlike categories), so a deactivated "Nequi" still
              blocks a new "Nequi". This search mirrors it: it does not filter by
              is_active, and the unique constraint guarantees at most one match.
              A concurrent duplicate raises DuplicateError on save.
            - Exact, case-sensitive match, like the constraint. Normalizing the
              name is the caller's job, before this call and before save.
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(PayMethod).where(
            PayMethod.user_id == user_id, PayMethod.name == name
        )
        with storage_errors("PayMethod"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(
        self,
        user_id: UUID,
        *,
        only_active: bool = True,
        paymethod_type: PayMethodType | None = None,
    ) -> list[PayMethod]:
        """Return the user's payment methods ordered by name.

        Fills the payment method list of the expense form (REQ-02: the
        "Medio de Pago/Cuenta" is mandatory).

        Rules:
            - Deactivated methods are hidden from new expenses (only_active=True
              by default, contract rule 6).
            - Every method is Bank, Cash or Digital Wallet; paymethod_type
              filters by one of them (02, section 2.2).
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(PayMethod).where(PayMethod.user_id == user_id)
        if only_active:
            stmt = stmt.where(PayMethod.is_active)
        if paymethod_type is not None:
            stmt = stmt.where(PayMethod.type == paymethod_type)
        stmt = stmt.order_by(PayMethod.name, PayMethod.id)
        with storage_errors("PayMethod"):
            return list(self._session.scalars(stmt))
