from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from src.schemas.catalog import ProductCreate, ProductRead
from src.services.catalog import CatalogService, CatalogValidationError


class FakeCatalogRepository:
    def __init__(self):
        self.created = None

    def list_products(self, user_id, store_id):
        return []

    def create_product(self, user_id, payload):
        self.created = (user_id, payload)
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


def test_catalog_service_normalizes_product_fields():
    repository = FakeCatalogRepository()
    user_id = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
    store_id = uuid4()

    product = CatalogService(repository).create_product(
        user_id,
        ProductCreate(
            store_id=store_id,
            sku="  emb-001 ",
            name="  Marmita 750 ml ",
        ),
    )

    assert product.sku == "EMB-001"
    assert product.name == "Marmita 750 ml"
    assert repository.created[0] == user_id


def test_catalog_service_rejects_blank_product_name():
    with pytest.raises(CatalogValidationError):
        CatalogService(FakeCatalogRepository()).create_product(
            uuid4(),
            ProductCreate(store_id=uuid4(), sku="EMB-001", name="   "),
        )
