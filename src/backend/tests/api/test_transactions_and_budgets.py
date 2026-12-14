from uuid import uuid4

from fastapi.testclient import TestClient

SAMPLE_CATEGORY_ID = str(uuid4())
SAMPLE_PAYMETHOD_ID = str(uuid4())


def test_expense_creation_contract_and_validation(client: TestClient) -> None:
    res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": SAMPLE_CATEGORY_ID,
            "paymethod_id": SAMPLE_PAYMETHOD_ID,
            "amount_cop": 45000,
            "date": "2026-12-13",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert {"status", "error", "alert", "expense"} <= body.keys()
    assert body["status"] == "Success"
    assert body["alert"] in (None, "Overrun")
    assert body["expense"]["record_state"] == "Active"

    # Non-positive amount must be rejected at schema boundary (422)
    zero_res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": SAMPLE_CATEGORY_ID,
            "paymethod_id": SAMPLE_PAYMETHOD_ID,
            "amount_cop": 0,
            "date": "2026-12-13",
        },
    )
    assert zero_res.status_code == 422

    # Extra fields (e.g., description, expense_type) must be rejected (extra="forbid")
    extra_res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": SAMPLE_CATEGORY_ID,
            "paymethod_id": SAMPLE_PAYMETHOD_ID,
            "amount_cop": 10000,
            "date": "2026-12-13",
            "description": "unsupported field",
        },
    )
    assert extra_res.status_code == 422


def test_expenses_list_and_param_validation(client: TestClient) -> None:
    list_res = client.get("/api/v1/expenses", params={"limit": 10, "offset": 0})
    assert list_res.status_code == 200
    body = list_res.json()
    assert {"items", "total", "limit", "offset"} <= body.keys()
    assert isinstance(body["items"], list)
    assert body["limit"] == 10
    assert body["offset"] == 0

    invalid_limit = client.get("/api/v1/expenses", params={"limit": 500})
    assert invalid_limit.status_code == 422

    invalid_uuid = client.get("/api/v1/expenses/not-a-uuid")
    assert invalid_uuid.status_code == 422


def test_income_contract_and_validation(client: TestClient) -> None:
    scheduled_res = client.post(
        "/api/v1/incomes",
        json={
            "source": "Freelance",
            "amount_cop": 800000,
            "expected_date": "2026-12-20",
        },
    )
    assert scheduled_res.status_code == 201
    assert scheduled_res.json()["status"] == "Success"
    assert scheduled_res.json()["income"]["record_state"] == "Scheduled"

    received_res = client.post(
        "/api/v1/incomes",
        json={
            "source": "Nómina",
            "amount_cop": 2500000,
            "expected_date": "2026-12-15",
            "actual_date": "2026-12-15",
        },
    )
    assert received_res.status_code == 201
    assert received_res.json()["income"]["record_state"] == "Received"

    invalid_amount = client.post(
        "/api/v1/incomes",
        json={"source": "Nómina", "amount_cop": -100, "expected_date": "2026-12-15"},
    )
    assert invalid_amount.status_code == 422

    list_res = client.get("/api/v1/incomes")
    assert list_res.status_code == 200
    assert {"items", "total", "limit", "offset"} <= list_res.json().keys()


def test_budgets_and_monthly_balances_contract(client: TestClient) -> None:
    create_res = client.post(
        "/api/v1/budgets",
        json={
            "month": 12,
            "year": 2026,
            "allocations": [{"category_id": SAMPLE_CATEGORY_ID, "allocated_amount": 600000}],
        },
    )
    assert create_res.status_code == 201
    budget_body = create_res.json()
    assert budget_body["currency"] == "COP"
    assert budget_body["total_budgeted"] == "600000.00"
    assert {"id", "month", "year", "currency", "total_budgeted", "created_at", "allocations"} <= budget_body.keys()

    empty_allocs = client.post(
        "/api/v1/budgets",
        json={"month": 12, "year": 2026, "allocations": []},
    )
    assert empty_allocs.status_code == 422

    invalid_month = client.post(
        "/api/v1/budgets",
        json={
            "month": 13,
            "year": 2026,
            "allocations": [{"category_id": SAMPLE_CATEGORY_ID, "allocated_amount": 1000}],
        },
    )
    assert invalid_month.status_code == 422

    period_res = client.get("/api/v1/budgets/period", params={"month": 12, "year": 2026})
    assert period_res.status_code in (200, 404)

    balance_res = client.get("/api/v1/balances/monthly", params={"month": 12, "year": 2026})
    assert balance_res.status_code == 200
    bal_body = balance_res.json()
    assert bal_body["currency"] == "COP"
    assert isinstance(bal_body["categories"], list)
