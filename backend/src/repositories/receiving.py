"""Persistência e conferência de recebimentos no Supabase Cloud."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from supabase import Client

from ..schemas.receiving import (
    PurchaseOrderItemRead,
    PurchaseOrderNotFoundError,
    PurchaseOrderRead,
    ReceiptCreate,
    ReceiptItemRead,
    ReceiptRead,
    ReceivingAuthorizationError,
    ReceivingStateError,
)


class ReceivingRepository(Protocol):
    def list_open_orders(self, user_id: UUID, store_id: UUID) -> list[PurchaseOrderRead]:
        """Lista pedidos aguardando conferência."""

    def register(self, user_id: UUID, payload: ReceiptCreate, idempotency_key: str) -> ReceiptRead:
        """Registra conferência e entrada das unidades aceitas."""


class SupabaseReceivingRepository:
    _order_select = (
        "id,store_id,supplier_id,status,ordered_at,expected_delivery_date,notes,"
        "suppliers!inner(name),purchase_order_items!inner(id,product_id,ordered_units,"
        "products!inner(name,sku))"
    )
    _receipt_select = "id,purchase_order_id,received_by,received_at,notes,receipt_items(id,purchase_order_item_id,received_units,accepted_units,damaged_units,notes)"

    def __init__(self, client: Client):
        self.client = client

    def list_open_orders(self, user_id: UUID, store_id: UUID) -> list[PurchaseOrderRead]:
        self._assert_receiving_access(user_id, store_id)
        response = (
            self.client.table("purchase_orders")
            .select(self._order_select)
            .eq("store_id", str(store_id))
            .in_("status", ["awaiting_delivery", "partially_received", "overdue"])
            .order("expected_delivery_date")
            .execute()
        )
        return [self._to_order_schema(row) for row in (response.data or [])]

    def register(self, user_id: UUID, payload: ReceiptCreate, idempotency_key: str) -> ReceiptRead:
        store_id = self._order_store(user_id, payload.purchase_order_id)
        self._assert_receiving_access(user_id, store_id)
        try:
            response = self.client.rpc(
                "register_receipt",
                {
                    "p_purchase_order_id": str(payload.purchase_order_id),
                    "p_received_by": str(user_id),
                    "p_notes": payload.notes,
                    "p_items": [item.model_dump(mode="json") for item in payload.items],
                    "p_idempotency_key": idempotency_key,
                },
            ).execute()
        except Exception as exc:
            self._raise_database_error(exc)
            raise
        row = self._rpc_row(response.data)
        receipt_id = row.get("id") if row else None
        if not receipt_id:
            raise PurchaseOrderNotFoundError("O recebimento não foi retornado pelo banco.")
        return self._get_receipt(UUID(str(receipt_id)))

    def _order_store(self, user_id: UUID, order_id: UUID) -> UUID:
        response = (
            self.client.table("purchase_orders")
            .select("store_id")
            .eq("id", str(order_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            raise PurchaseOrderNotFoundError("O pedido de compra não foi encontrado.")
        return UUID(str(response.data[0]["store_id"]))

    def _get_receipt(self, receipt_id: UUID) -> ReceiptRead:
        response = (
            self.client.table("receipts")
            .select(self._receipt_select)
            .eq("id", str(receipt_id))
            .single()
            .execute()
        )
        if not response.data:
            raise PurchaseOrderNotFoundError("O recebimento não foi encontrado.")
        row = response.data
        return ReceiptRead(
            id=row["id"],
            purchase_order_id=row["purchase_order_id"],
            received_by=row["received_by"],
            received_at=row["received_at"],
            notes=row.get("notes"),
            items=[
                ReceiptItemRead(
                    id=item["id"],
                    purchase_order_item_id=item["purchase_order_item_id"],
                    received_units=item["received_units"],
                    accepted_units=item["accepted_units"],
                    damaged_units=item["damaged_units"],
                    notes=item.get("notes"),
                )
                for item in row.get("receipt_items") or []
            ],
        )

    def _to_order_schema(self, row: dict) -> PurchaseOrderRead:
        supplier = self._nested_dict(row.get("suppliers"))
        items = row.get("purchase_order_items") or []
        totals = self._receipt_totals(row["id"])
        order_items = []
        for item in items:
            product = self._nested_dict(item.get("products"))
            item_totals = totals.get(item["id"], {})
            received = int(item_totals.get("received_units", 0))
            order_items.append(
                PurchaseOrderItemRead(
                    id=item["id"],
                    product_id=item["product_id"],
                    product_name=product.get("name", "Produto"),
                    product_sku=product.get("sku", ""),
                    ordered_units=item["ordered_units"],
                    received_units=received,
                    accepted_units=int(item_totals.get("accepted_units", 0)),
                    damaged_units=int(item_totals.get("damaged_units", 0)),
                    remaining_units=max(int(item["ordered_units"]) - received, 0),
                )
            )
        return PurchaseOrderRead(
            id=row["id"],
            store_id=row["store_id"],
            supplier_id=row["supplier_id"],
            supplier_name=supplier.get("name", "Fornecedor"),
            status=row["status"],
            ordered_at=row.get("ordered_at"),
            expected_delivery_date=row.get("expected_delivery_date"),
            notes=row.get("notes"),
            items=order_items,
        )

    def _receipt_totals(self, order_id: str) -> dict[str, dict[str, int]]:
        response = (
            self.client.table("receipts")
            .select("receipt_items(purchase_order_item_id,received_units,accepted_units,damaged_units)")
            .eq("purchase_order_id", str(order_id))
            .execute()
        )
        totals: dict[str, dict[str, int]] = {}
        for receipt in response.data or []:
            for item in receipt.get("receipt_items") or []:
                item_id = str(item["purchase_order_item_id"])
                current = totals.setdefault(
                    item_id, {"received_units": 0, "accepted_units": 0, "damaged_units": 0}
                )
                for key in current:
                    current[key] += int(item[key])
        return totals

    def _assert_receiving_access(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .execute()
        )
        for row in response.data or []:
            role = self._nested_dict(row.get("roles"))
            if role.get("slug") in {"receiving", "manager"}:
                return
        raise ReceivingAuthorizationError(
            "Somente recebimento ou gestores podem operar os pedidos da loja."
        )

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
        if "42501" in message or "recebimento" in message and "somente" in message:
            raise ReceivingAuthorizationError(str(exc)) from exc
        if "p0002" in message or "pedido" in message and "encontrado" in message:
            raise PurchaseOrderNotFoundError(str(exc)) from exc
        if "55000" in message or "estado" in message or "disponível" in message:
            raise ReceivingStateError(str(exc)) from exc
        if "22023" in message or "quantidade" in message or "item" in message:
            raise ValueError(str(exc)) from exc
