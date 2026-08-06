"""Casos de uso do catálogo."""

from uuid import UUID

from ..repositories.catalog import CatalogRepository
from ..schemas.catalog import ProductCreate, ProductRead


class CatalogValidationError(ValueError):
    """Dados de produto não atendem às regras de negócio."""


class CatalogService:
    def __init__(self, repository: CatalogRepository):
        self.repository = repository

    def list_products(self, user_id: UUID, store_id: UUID) -> list[ProductRead]:
        return self.repository.list_products(user_id, store_id)

    def create_product(self, user_id: UUID, payload: ProductCreate) -> ProductRead:
        sku = payload.sku.strip().upper()
        name = payload.name.strip()
        if not sku:
            raise CatalogValidationError("O SKU é obrigatório.")
        if not name:
            raise CatalogValidationError("O nome do produto é obrigatório.")

        normalized_payload = payload.model_copy(update={"sku": sku, "name": name})
        return self.repository.create_product(user_id, normalized_payload)
