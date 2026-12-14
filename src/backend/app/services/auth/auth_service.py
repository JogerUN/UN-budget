"""Auth / User Management service (Need-01, BR-04) using stdlib scrypt."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from uuid import UUID

from app.models import User
from app.repositories.exceptions import DuplicateError
from app.repositories.financial_registry_repository import FinancialRegistryRepository
from app.repositories.user_repository import UserRepository
from app.services.categories.category_service import seed_default_categories


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt),
        n=2**14,
        r=8,
        p=1,
    )
    return f"scrypt${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    _, salt_hex, expected_hex = parts
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )
    return hmac.compare_digest(digest.hex(), expected_hex)


class AuthService:
    def __init__(
        self,
        users_repo: UserRepository,
        finance_repo: FinancialRegistryRepository,
    ) -> None:
        self.users_repo = users_repo
        self.finance_repo = finance_repo

    def register_user(
        self,
        *,
        first_name: str,
        last_name: str,
        email: str,
        password: str,
    ) -> User:
        normalized_email = email.strip().lower()
        if self.users_repo.exists_by_email(normalized_email):
            raise DuplicateError("User", "email", "Email is already registered")

        user = User(
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
        )
        saved_user = self.users_repo.save(user)
        # BR-04: copy default categories for each new user
        seed_default_categories(self.finance_repo, saved_user.id)
        return saved_user

    def authenticate(self, *, email: str, password: str) -> User | None:
        user = self.users_repo.get_by_email(email.strip().lower())
        if user is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    def get_user(self, user_id: UUID) -> User | None:
        return self.users_repo.get_by_id(user_id)
