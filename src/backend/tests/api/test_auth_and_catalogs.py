from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.deps import get_category_service
from app.main import app
from app.repositories.exceptions import StorageError


def test_openapi_schema_exposes_v1_routes(client: TestClient) -> None:
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/expenses" in paths
    assert "/api/v1/incomes" in paths
    assert "/api/v1/budgets" in paths
    assert "/api/v1/budgets/period" in paths
    assert "/api/v1/categories" in paths
    assert "/api/v1/paymethods" in paths
    assert "/api/v1/balances/monthly" in paths


def test_auth_contract_and_validation(client: TestClient) -> None:
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Joger",
            "last_name": "Munoz",
            "email": "joger@example.com",
            "password": "securepassword123",
        },
    )
    assert reg_res.status_code == 201
    reg_body = reg_res.json()
    assert {"id", "first_name", "last_name", "email", "registration_date"} <= reg_body.keys()

    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Joger",
            "last_name": "Munoz",
            "email": "joger@example.com",
            "password": "securepassword123",
        },
    )
    assert dup_res.status_code == 409

    short_pw = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Joger",
            "last_name": "Munoz",
            "email": "other@example.com",
            "password": "123",
        },
    )
    assert short_pw.status_code == 422

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "joger@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "joger@example.com", "password": "securepassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert login_res.json()["token_type"] == "bearer"
    assert isinstance(token, str)

    me_token_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_token_res.status_code == 200
    assert me_token_res.json()["email"] == "joger@example.com"

    bad_token_res = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token"})
    assert bad_token_res.status_code == 401

    me_fallback_res = client.get("/api/v1/auth/me")
    assert me_fallback_res.status_code == 200
    assert {"id", "first_name", "last_name", "email", "registration_date"} <= me_fallback_res.json().keys()


def test_categories_contract_and_validation(client: TestClient, fake_store) -> None:
    list_res = client.get("/api/v1/categories", params={"category_type": "Need"})
    assert list_res.status_code == 200
    assert isinstance(list_res.json(), list)
    assert len(list_res.json()) == 1
    assert all(c["type"] == "Need" for c in list_res.json())

    create_res = client.post(
        "/api/v1/categories",
        json={"name": "Transporte", "type": "Need"},
    )
    assert create_res.status_code == 201
    cat_body = create_res.json()
    assert {"id", "name", "type", "is_custom", "is_active"} <= cat_body.keys()
    assert cat_body["is_custom"] is True

    dup_res = client.post(
        "/api/v1/categories",
        json={"name": "Transporte", "type": "Need"},
    )
    assert dup_res.status_code == 409

    patch_res = client.patch(
        f"/api/v1/categories/{cat_body['id']}",
        json={"name": "Movilidad"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Movilidad"

    delete_default = client.delete(f"/api/v1/categories/{fake_store.default_category_id}")
    assert delete_default.status_code == 400

    delete_custom = client.delete(f"/api/v1/categories/{cat_body['id']}")
    assert delete_custom.status_code == 204

    invalid_type = client.post(
        "/api/v1/categories",
        json={"name": "Invalida", "type": "UnknownType"},
    )
    assert invalid_type.status_code == 422

    extra_field = client.post(
        "/api/v1/categories",
        json={"name": "Transporte", "type": "Need", "unexpected": True},
    )
    assert extra_field.status_code == 422

    invalid_uuid = client.delete("/api/v1/categories/not-a-uuid")
    assert invalid_uuid.status_code == 422

    missing_uuid = client.delete(f"/api/v1/categories/{uuid4()}")
    assert missing_uuid.status_code == 404


def test_paymethods_contract_and_validation(client: TestClient) -> None:
    list_res = client.get("/api/v1/paymethods", params={"paymethod_type": "Cash"})
    assert list_res.status_code == 200
    assert isinstance(list_res.json(), list)
    assert len(list_res.json()) == 1
    assert all(p["type"] == "Cash" for p in list_res.json())

    create_res = client.post(
        "/api/v1/paymethods",
        json={"name": "Bancolombia", "type": "Bank"},
    )
    assert create_res.status_code == 201
    pm_body = create_res.json()
    assert {"id", "name", "type", "is_active"} <= pm_body.keys()

    dup_res = client.post(
        "/api/v1/paymethods",
        json={"name": "Bancolombia", "type": "Bank"},
    )
    assert dup_res.status_code == 409

    patch_res = client.patch(
        f"/api/v1/paymethods/{pm_body['id']}",
        json={"name": "Bancolombia Ahorros"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Bancolombia Ahorros"

    delete_res = client.delete(f"/api/v1/paymethods/{pm_body['id']}")
    assert delete_res.status_code == 204

    invalid_type = client.post(
        "/api/v1/paymethods",
        json={"name": "Crypto", "type": "Bitcoin"},
    )
    assert invalid_type.status_code == 422

    invalid_uuid = client.patch("/api/v1/paymethods/not-a-uuid", json={"name": "New"})
    assert invalid_uuid.status_code == 422


def test_storage_error_maps_to_503(client: TestClient) -> None:
    class FailingCategoryService:
        def list_categories(self, *args, **kwargs):
            raise StorageError("db down")

    app.dependency_overrides[get_category_service] = lambda: FailingCategoryService()
    res = client.get("/api/v1/categories")
    assert res.status_code == 503
