"""User Repository component (Deliverable 01, section 2.2) — user accounts (Need-01).

Team contract: docs/contracts/repositories.md, section ``UserRepository``.
Used by User Management only:  users = UserRepository(session)

No delete for now (team decision 11; how to delete an account is still an open
question in Deliverable 02, section 5).
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models import User
from app.repositories.db_errors import flush_or_raise, storage_errors


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: UUID) -> User | None:
        """Return the user with that id, or None.

        User Management loads the authenticated user with it; every other
        repository then filters by that same user_id.

        Rules:
            - Need-01: each user only sees their own data, and this id is the one
              all the other queries filter by (contract rule 5).
            - Contract rule 2: None when not found.
        """
        with storage_errors("User"):
            return self._session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """Return the user with that email, compared in lowercase, or None.

        Used to sign in: "Ana@Mail.com" finds the account stored as "ana@mail.com".

        Rules:
            - contracts.py: the email is compared in lowercase.
            - 02, section 2.4: accounts are unique by email. UNIQUE (email) is case-
              sensitive, so User Management must store emails in lowercase for
              this search to find at most one account.
            - Contract rule 2: None when not found.
        """
        stmt = select(User).where(func.lower(User.email) == email.lower())
        with storage_errors("User"):
            return self._session.scalars(stmt).one_or_none()

    def exists_by_email(self, email: str) -> bool:
        """Return True if an account already uses that email (compared in lowercase).

        Used at sign-up, before creating the account. Asks the database with
        EXISTS, without loading the user or its password hash.

        Rules:
            - 02, section 2.4: accounts are unique by email. A concurrent sign-up with the
              same email still fails on save with DuplicateError(field="email").
        """
        stmt = select(exists().where(func.lower(User.email) == email.lower()))
        with storage_errors("User"):
            return bool(self._session.scalar(stmt))

    def save(self, user: User) -> User:
        """Create or update a user: add + flush, no commit.

        Rules:
            - 02, section 2.4: only password_hash is stored, never the password; hashing
              is User Management's job, before this call.
            - UNIQUE (email): a taken email raises DuplicateError(field="email")
              (contracts.py).
            - Contract rules 1 and 3, as in FinancialRegistryRepository.save.
        """
        self._session.add(user)
        flush_or_raise(self._session, "User")
        return user
