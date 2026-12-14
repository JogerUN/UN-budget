import os
from collections.abc import Generator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

for _key, _value in {
    "POSTGRES_HOST": "localhost",
    "POSTGRES_USER": "test",
    "POSTGRES_PASSWORD": "test",
    "POSTGRES_DB": "test",
}.items():
    os.environ.setdefault(_key, _value)

from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402


def _override_get_db() -> Generator[MagicMock, None, None]:
    yield MagicMock()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
