from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.v1.dependencies import get_catalog_service, get_current_user
from src.main import app
from src.repositories.catalog import CatalogAuthorizationError
from src.schemas.catalog import ProductRead
from src.services.catalog import CatalogService


class FakeCatalogService:
    def list_products(self, user_id, store_id):
        return []

    def create_product(self, user_id, payload):
        now = datetime.now(timezone.utc)
        return ProductRead(
            id=uuid4(),
            store_id=payload.store_id,
            sku=payload.sku,
            name=payload.name,
            active=True,
            reorder_lead_time_days=payload.reorder_lead_time_days,
            safety_coverage_days=payload.safety_coverage_days,
            created_at=now,
            updated_at=now,
        )


def test_products_route_is_registered():
    paths = {route.path for route in app.routes}

    assert "/api/v1/products" in paths


def test_products_require_authentication():
    response = TestClient(app).get(f"/api/v1/products?store_id={uuid4()}")

    assert response.status_code == 401


def test_products_can_be_created_through_service():
    app.dependency_overrides[get_current_user] = lambda: type(
        "User", (), {"id": uuid4(), "email": "manager@example.com"}
    )()
    app.dependency_overrides[get_catalog_service] = lambda: FakeCatalogService()

    response = TestClient(app).post(
        "/api/v1/products",
        json={"store_id": str(uuid4()), "sku": "EMB-001", "name": "Marmita 750 ml"},
    )

    assert response.status_code == 201
    assert response.json()["sku"] == "EMB-001"


def test_products_return_forbidden_without_store_access():
    class ForbiddenCatalogService(FakeCatalogService):
        def list_products(self, user_id, store_id):
            raise CatalogAuthorizationError("sem acesso")

    app.dependency_overrides[get_current_user] = lambda: type(
        "User", (), {"id": uuid4(), "email": "user@example.com"}
    )()
    app.dependency_overrides[get_catalog_service] = lambda: CatalogService(
        ForbiddenCatalogService()
    )

    response = TestClient(app).get(f"/api/v1/products?store_id={uuid4()}")

    assert response.status_code == 403


def teardown_function():
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_catalog_service, None)
