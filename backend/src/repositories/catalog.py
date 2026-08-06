"""Persistência e autorização do catálogo no Supabase Cloud."""

from typing import Protocol
from uuid import UUID

from supabase import Client

from ..schemas.catalog import ProductCreate, ProductRead


class CatalogAuthorizationError(PermissionError):
    """Usuário não pode acessar ou alterar o catálogo da loja."""


class ProductAlreadyExistsError(ValueError):
    """SKU já cadastrado para a loja."""


class CatalogRepository(Protocol):
    def list_products(self, user_id: UUID, store_id: UUID) -> list[ProductRead]:
        """Lista produtos ativos de uma loja permitida ao usuário."""

    def create_product(self, user_id: UUID, payload: ProductCreate) -> ProductRead:
        """Cria produto para um gestor da loja."""


class SupabaseCatalogRepository:
    """Implementação do catálogo usando a service role no backend."""

    _select = (
        "id,store_id,sku,name,active,reorder_lead_time_days,safety_coverage_days,"
        "created_at,updated_at"
    )

    def __init__(self, client: Client):
        self.client = client

    def list_products(self, user_id: UUID, store_id: UUID) -> list[ProductRead]:
        self._assert_store_member(user_id, store_id)
        response = (
            self.client.table("products")
            .select(self._select)
            .eq("store_id", str(store_id))
            .eq("active", True)
            .order("name")
            .execute()
        )
        return [self._to_schema(row) for row in (response.data or [])]

    def create_product(self, user_id: UUID, payload: ProductCreate) -> ProductRead:
        self._assert_manager(user_id, payload.store_id)
        try:
            response = (
                self.client.table("products")
                .insert(
                    {
                        "store_id": str(payload.store_id),
                        "sku": payload.sku,
                        "name": payload.name,
                        "reorder_lead_time_days": payload.reorder_lead_time_days,
                        "safety_coverage_days": payload.safety_coverage_days,
                    }
                )
                .select(self._select)
                .single()
                .execute()
            )
        except Exception as exc:
            if "products_store_id_sku_key" in str(exc) or "duplicate key" in str(exc).lower():
                raise ProductAlreadyExistsError(
                    "Já existe um produto com este SKU nesta loja."
                ) from exc
            raise

        if not response.data:
            raise RuntimeError("O Supabase não retornou o produto criado.")
        return self._to_schema(response.data)

    def _assert_store_member(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            raise CatalogAuthorizationError("O usuário não possui acesso à loja informada.")

    def _assert_manager(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .execute()
        )
        for row in response.data or []:
            roles = row.get("roles")
            role = roles[0] if isinstance(roles, list) and roles else roles
            if isinstance(role, dict) and role.get("slug") == "manager":
                return
        raise CatalogAuthorizationError("Somente gestores podem cadastrar produtos.")

    @staticmethod
    def _to_schema(row: dict) -> ProductRead:
        return ProductRead(
            id=row["id"],
            store_id=row["store_id"],
            sku=row["sku"],
            name=row["name"],
            active=row["active"],
            reorder_lead_time_days=row["reorder_lead_time_days"],
            safety_coverage_days=row["safety_coverage_days"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
