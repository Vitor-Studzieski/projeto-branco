"""Persistência da contagem mensal usando o Supabase Cloud."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol
from uuid import UUID

from supabase import Client

from ..schemas.inventory import (
    InventoryCountAuthorizationError,
    InventoryCountItemRead,
    InventoryCountItemUpdate,
    InventoryCountNotFoundError,
    InventoryCountOpen,
    InventoryCountRead,
    InventoryCountStateError,
)


class InventoryRepository(Protocol):
    def current(self, user_id: UUID, store_id: UUID) -> InventoryCountRead | None:
        """Retorna a contagem aberta mais recente da loja."""

    def open(self, user_id: UUID, payload: InventoryCountOpen) -> InventoryCountRead:
        """Abre uma contagem mensal idempotente para a loja."""

    def update_item(
        self,
        user_id: UUID,
        count_id: UUID,
        product_id: UUID,
        payload: InventoryCountItemUpdate,
    ) -> InventoryCountRead:
        """Salva a quantidade contada de um produto."""

    def close(self, user_id: UUID, count_id: UUID, idempotency_key: str) -> InventoryCountRead:
        """Fecha a contagem e gera ajustes de estoque."""


class SupabaseInventoryRepository:
    _select = (
        "id,store_id,reference_month,status,opened_at,closed_at,created_by,"
        "inventory_count_items(id,inventory_count_id,product_id,counted_units,counted_at,notes,"
        "products!inner(name,sku))"
    )

    def __init__(self, client: Client):
        self.client = client

    def current(self, user_id: UUID, store_id: UUID) -> InventoryCountRead | None:
        self._assert_store_role(user_id, store_id)
        response = (
            self.client.table("inventory_counts")
            .select(self._select)
            .eq("store_id", str(store_id))
            .eq("status", "open")
            .order("reference_month", desc=True)
            .limit(1)
            .execute()
        )
        if not response.data:
            return None
        return self._to_schema(response.data[0])

    def open(self, user_id: UUID, payload: InventoryCountOpen) -> InventoryCountRead:
        self._assert_store_role(user_id, payload.store_id)
        try:
            response = self.client.rpc(
                "open_inventory_count",
                {
                    "p_store_id": str(payload.store_id),
                    "p_created_by": str(user_id),
                    "p_reference_month": payload.reference_month.isoformat(),
                },
            ).execute()
        except Exception as exc:
            self._raise_database_error(exc)
            raise
        row = self._rpc_row(response.data)
        count_id = row.get("id") if row else None
        if not count_id:
            raise InventoryCountNotFoundError("A abertura não retornou a contagem criada.")
        return self._get_detail(UUID(str(count_id)))

    def update_item(
        self,
        user_id: UUID,
        count_id: UUID,
        product_id: UUID,
        payload: InventoryCountItemUpdate,
    ) -> InventoryCountRead:
        store_id = self._assert_count_access(user_id, count_id)
        current = (
            self.client.table("inventory_counts")
            .select("id,status")
            .eq("id", str(count_id))
            .single()
            .execute()
        )
        if not current.data:
            raise InventoryCountNotFoundError("A contagem não foi encontrada.")
        if current.data["status"] != "open":
            raise InventoryCountStateError("Somente contagens abertas podem ser lançadas.")

        response = (
            self.client.table("inventory_count_items")
            .update(
                {
                    "counted_units": payload.counted_units,
                    "counted_at": datetime.now(timezone.utc).isoformat(),
                    "notes": payload.notes,
                }
            )
            .eq("inventory_count_id", str(count_id))
            .eq("product_id", str(product_id))
            .select("id")
            .execute()
        )
        if not response.data:
            raise InventoryCountNotFoundError("O produto não pertence à contagem informada.")
        return self._get_detail(count_id, store_id=store_id)

    def close(self, user_id: UUID, count_id: UUID, idempotency_key: str) -> InventoryCountRead:
        self._assert_count_access(user_id, count_id)
        try:
            response = self.client.rpc(
                "close_inventory_count",
                {
                    "p_count_id": str(count_id),
                    "p_closed_by": str(user_id),
                    "p_idempotency_key": idempotency_key,
                },
            ).execute()
        except Exception as exc:
            self._raise_database_error(exc)
            raise
        row = self._rpc_row(response.data)
        closed_id = row.get("id") if row else None
        if not closed_id:
            raise InventoryCountNotFoundError("O fechamento não retornou a contagem.")
        return self._get_detail(UUID(str(closed_id)))

    def _get_detail(self, count_id: UUID, store_id: UUID | None = None) -> InventoryCountRead:
        query = self.client.table("inventory_counts").select(self._select).eq("id", str(count_id))
        if store_id is not None:
            query = query.eq("store_id", str(store_id))
        response = query.single().execute()
        if not response.data:
            raise InventoryCountNotFoundError("A contagem não foi encontrada.")
        return self._to_schema(response.data)

    def _assert_count_access(self, user_id: UUID, count_id: UUID) -> UUID:
        response = (
            self.client.table("inventory_counts")
            .select("store_id")
            .eq("id", str(count_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            raise InventoryCountNotFoundError("A contagem não foi encontrada.")
        store_id = UUID(str(response.data[0]["store_id"]))
        self._assert_store_role(user_id, store_id)
        return store_id

    def _assert_store_role(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .execute()
        )
        allowed = {"kitchen", "manager"}
        for row in response.data or []:
            role = self._nested_dict(row.get("roles"))
            if role.get("slug") in allowed:
                return
        raise InventoryCountAuthorizationError(
            "Somente cozinha ou gestores podem operar a contagem da loja."
        )

    def _to_schema(self, row: dict) -> InventoryCountRead:
        count_id = row["id"]
        store_id = UUID(str(row["store_id"]))
        product_ids = [item["product_id"] for item in row.get("inventory_count_items") or []]
        balances = self._balances(store_id, product_ids)
        items = []
        for item in row.get("inventory_count_items") or []:
            product = self._nested_dict(item.get("products"))
            items.append(
                InventoryCountItemRead(
                    id=item["id"],
                    inventory_count_id=count_id,
                    product_id=item["product_id"],
                    product_name=product.get("name", "Produto"),
                    product_sku=product.get("sku", ""),
                    current_stock_units=balances.get(item["product_id"], 0),
                    counted_units=item["counted_units"],
                    counted_at=item.get("counted_at"),
                    notes=item.get("notes"),
                )
            )
        return InventoryCountRead(
            id=count_id,
            store_id=store_id,
            reference_month=row["reference_month"],
            status=row["status"],
            opened_at=row["opened_at"],
            closed_at=row.get("closed_at"),
            created_by=row["created_by"],
            items=items,
        )

    def _balances(self, store_id: UUID, product_ids: list[str]) -> dict[str, int]:
        if not product_ids:
            return {}
        response = (
            self.client.table("inventory_movements")
            .select("product_id,quantity_delta")
            .eq("store_id", str(store_id))
            .in_("product_id", product_ids)
            .execute()
        )
        balances: dict[str, int] = {}
        for row in response.data or []:
            product_id = str(row["product_id"])
            balances[product_id] = balances.get(product_id, 0) + int(row["quantity_delta"])
        return balances

    @staticmethod
    def _nested_dict(value: object) -> dict:
        if isinstance(value, list):
            return value[0] if value and isinstance(value[0], dict) else {}
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _rpc_row(data: object) -> dict:
        if isinstance(data, list):
            return data[0] if data and isinstance(data[0], dict) else {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _raise_database_error(exc: Exception) -> None:
        message = str(exc).lower()
        if "42501" in message or "cozinha ou gestores" in message:
            raise InventoryCountAuthorizationError(str(exc)) from exc
        if "p0002" in message or "não foi encontrada" in message:
            raise InventoryCountNotFoundError(str(exc)) from exc
        if "55000" in message or "contagem" in message and "aberta" in message:
            raise InventoryCountStateError(str(exc)) from exc
        if "22023" in message or "contagem" in message or "produto" in message:
            raise ValueError(str(exc)) from exc
