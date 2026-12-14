"""Fixtures for the persistence integration tests (REQ-01 and REQ-02).

These tests run against a real PostgreSQL database, the same engine the project
uses, but in a database separated from the development data:

* The connection string comes from ``TEST_DATABASE_URL``. If it is not set,
  the integration tests are skipped (unit tests keep running).
* As a safety guard, the run aborts if the URL is not PostgreSQL, if the
  database name does not contain "test", or if it points to the same database
  as ``DATABASE_URL``. The schema is dropped and recreated at the start, so
  this must never touch the development database.
* Every test runs inside an outer transaction that is rolled back at the end,
  so no test leaves data behind and tests do not depend on each other.

Example::

    export TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:5433/unbudget_test"
    pytest tests -v
"""

import os
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# --- Project imports: adjust these paths if they differ in the repository ---
from app.models import Base, Category, CategoryType, PayMethod, PayMethodType, User
from app.repositories import FinancialRegistryRepository
# -----------------------------------------------------------------------------


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: tests that need the PostgreSQL test database (TEST_DATABASE_URL)",
    )


def _resolve_test_database_url() -> str:
    """Return TEST_DATABASE_URL only if it is safe to drop and recreate its schema."""
    raw_url = os.getenv("TEST_DATABASE_URL")
    if not raw_url:
        pytest.skip("TEST_DATABASE_URL is not set: persistence integration tests skipped.")

    test_url = make_url(raw_url)

    if test_url.get_backend_name() != "postgresql":
        pytest.exit(
            "Integration tests must run on PostgreSQL, the same engine as the project.",
            returncode=1,
        )

    if "test" not in (test_url.database or "").lower():
        pytest.exit(
            "Safety guard: the test database name must contain 'test' "
            "(for example 'unbudget_test').",
            returncode=1,
        )

    dev_raw_url = os.getenv("DATABASE_URL")
    if dev_raw_url:
        dev_url = make_url(dev_raw_url)
        same_database = (
            (dev_url.host, dev_url.port or 5432, dev_url.database)
            == (test_url.host, test_url.port or 5432, test_url.database)
        )
        if same_database:
            pytest.exit(
                "TEST_DATABASE_URL points to the same database as DATABASE_URL "
                "(development data). Use a separate test database.",
                returncode=1,
            )

    return raw_url


@pytest.fixture(scope="session")
def engine():
    """Engine bound to the test database, with a fresh schema built from the ORM models."""
    engine = create_engine(_resolve_test_database_url(), pool_pre_ping=True)

    # The schema (tables, UNIQUE, CHECK, partial indexes) comes from the same
    # models the application uses, so the constraints under test are the real ones.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    yield engine

    engine.dispose()


@pytest.fixture()
def db_session(engine):
    """Session joined to an outer transaction that is rolled back after each test.

    ``join_transaction_mode="create_savepoint"`` makes the session work on a
    SAVEPOINT of the outer transaction, so even a commit inside the code under
    test cannot persist data beyond the test.
    """
    connection = engine.connect()
    outer_transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture()
def repo(db_session):
    """Repository under test, built exactly as the services build it."""
    return FinancialRegistryRepository(db_session)


@pytest.fixture()
def user(db_session):
    """Owner of the test data. Inserted directly, without the repository under test."""
    owner = User(
        id=uuid.uuid4(),
        first_name="Ana",
        last_name="Prueba",
        email="ana.presupuesto@test.unal.edu.co",
        password_hash="not-a-real-hash",
    )
    db_session.add(owner)
    db_session.flush()
    return owner


@pytest.fixture()
def categories(db_session, user):
    """Two active categories of the user: one 'Need' and one 'Want' (BR-05)."""
    rent = Category(
        id=uuid.uuid4(),
        user_id=user.id,
        name="Arriendo",
        type=CategoryType("Need"),
        is_custom=False,
        is_active=True,
    )
    leisure = Category(
        id=uuid.uuid4(),
        user_id=user.id,
        name="Entretenimiento",
        type=CategoryType("Want"),
        is_custom=False,
        is_active=True,
    )
    db_session.add_all([rent, leisure])
    db_session.flush()
    return rent, leisure

@pytest.fixture()
def paymethod(db_session, user):
    """Active payment method of the user, required by every expense (REQ-02)."""
    cash = PayMethod(
        id=uuid.uuid4(),
        user_id=user.id,
        name="Efectivo",
        type=PayMethodType("Cash"),
        is_active=True,
    )
    db_session.add(cash)
    db_session.flush()
    return cash
