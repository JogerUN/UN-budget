from uuid import uuid4

from fastapi.testclient import TestClient


def test_expense_creation_contract_and_validation(client: TestClient, fake_store) -> None:
    cat_id = str(fake_store.default_category_id)
    pm_id = str(fake_store.default_paymethod_id)

    res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat_id,
            "paymethod_id": pm_id,
            "amount_cop": 45000,
            "date": "2026-12-13",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert {"status", "error", "alert", "expense"} <= body.keys()
    assert body["status"] == "Success"
    assert body["alert"] is None
    assert body["expense"]["record_state"] == "Active"

    expense_id = body["expense"]["id"]
    patch_res = client.patch(
        f"/api/v1/expenses/{expense_id}",
        json={"amount_cop": 50000},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["expense"]["amount_cop"] == "50000.00"

    delete_res = client.delete(f"/api/v1/expenses/{expense_id}")
    assert delete_res.status_code == 204
    assert client.get(f"/api/v1/expenses/{expense_id}").status_code == 404

    # Non-existent category_id must be rejected by service (400 InvalidData)
    bad_cat_res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": str(uuid4()),
            "paymethod_id": pm_id,
            "amount_cop": 10000,
            "date": "2026-12-13",
        },
    )
    assert bad_cat_res.status_code == 400

    # Non-positive amount must be rejected at schema boundary (422)
    zero_res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat_id,
            "paymethod_id": pm_id,
            "amount_cop": 0,
            "date": "2026-12-13",
        },
    )
    assert zero_res.status_code == 422

    # Extra fields (e.g., description, expense_type) must be rejected (extra="forbid")
    extra_res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat_id,
            "paymethod_id": pm_id,
            "amount_cop": 10000,
            "date": "2026-12-13",
            "description": "unsupported field",
        },
    )
    assert extra_res.status_code == 422


def test_expenses_list_and_param_validation(client: TestClient, fake_store) -> None:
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

    missing_uuid = client.get(f"/api/v1/expenses/{uuid4()}")
    assert missing_uuid.status_code == 404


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
    inc_id = received_res.json()["income"]["id"]
    assert received_res.json()["income"]["record_state"] == "Received"

    patch_res = client.patch(f"/api/v1/incomes/{inc_id}", json={"amount_cop": 2600000})
    assert patch_res.status_code == 200
    assert patch_res.json()["income"]["amount_cop"] == "2600000.00"

    delete_res = client.delete(f"/api/v1/incomes/{inc_id}")
    assert delete_res.status_code == 204
    assert client.get(f"/api/v1/incomes/{inc_id}").status_code == 404

    invalid_amount = client.post(
        "/api/v1/incomes",
        json={"source": "Nómina", "amount_cop": -100, "expected_date": "2026-12-15"},
    )
    assert invalid_amount.status_code == 422

    list_res = client.get("/api/v1/incomes")
    assert list_res.status_code == 200
    assert {"items", "total", "limit", "offset"} <= list_res.json().keys()
    assert list_res.json()["total"] == 1


def test_budgets_overrun_and_monthly_balances_contract(
    client: TestClient, fake_store
) -> None:
    cat_id = str(fake_store.default_category_id)
    pm_id = str(fake_store.default_paymethod_id)

    missing_period = client.get("/api/v1/budgets/period", params={"month": 12, "year": 2026})
    assert missing_period.status_code == 404

    create_res = client.post(
        "/api/v1/budgets",
        json={
            "month": 12,
            "year": 2026,
            "allocations": [{"category_id": cat_id, "allocated_amount": 100000}],
        },
    )
    assert create_res.status_code == 201
    budget_body = create_res.json()
    assert budget_body["currency"] == "COP"
    assert budget_body["total_budgeted"] == "100000.00"
    assert {"id", "month", "year", "currency", "total_budgeted", "created_at", "allocations"} <= budget_body.keys()

    dup_res = client.post(
        "/api/v1/budgets",
        json={
            "month": 12,
            "year": 2026,
            "allocations": [{"category_id": cat_id, "allocated_amount": 200000}],
        },
    )
    assert dup_res.status_code == 409

    empty_allocs = client.post(
        "/api/v1/budgets",
        json={"month": 11, "year": 2026, "allocations": []},
    )
    assert empty_allocs.status_code == 422

    invalid_month = client.post(
        "/api/v1/budgets",
        json={
            "month": 13,
            "year": 2026,
            "allocations": [{"category_id": cat_id, "allocated_amount": 1000}],
        },
    )
    assert invalid_month.status_code == 422

    period_res = client.get("/api/v1/budgets/period", params={"month": 12, "year": 2026})
    assert period_res.status_code == 200

    # Trigger Overrun alert (120,000 > 100,000 budget) while still returning 201
    overrun_res = client.post(
        "/api/v1/expenses",
        json={
            "category_id": cat_id,
            "paymethod_id": pm_id,
            "amount_cop": 120000,
            "date": "2026-12-13",
        },
    )
    assert overrun_res.status_code == 201
    assert overrun_res.json()["status"] == "Success"
    assert overrun_res.json()["alert"] == "Overrun"

    balance_res = client.get("/api/v1/balances/monthly", params={"month": 12, "year": 2026})
    assert balance_res.status_code == 200
    bal_body = balance_res.json()
    assert bal_body["currency"] == "COP"
    assert bal_body["total_budgeted_cop"] == "100000.00"
    assert bal_body["total_spent_cop"] == "120000.00"
    assert bal_body["categories"][0]["is_overrun"] is True
