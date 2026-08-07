"""Persistência de pedidos de compra no Supabase Cloud."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Protocol
from uuid import UUID

from supabase import Client

from ..schemas.purchase_orders import (
    PurchaseOrderAuthorizationError,
    PurchaseOrderCreate,
    PurchaseOrderItemRead,
    PurchaseOrderNotFoundError,
    PurchaseOrderRead,
    PurchaseOrderStateError,
)


class PurchaseOrderRepository(Protocol):
    def list_for_user(self, user_id: UUID, store_id: UUID) -> list[PurchaseOrderRead]:
        """Lista pedidos da loja autorizada."""

    def create(self, user_id: UUID, payload: PurchaseOrderCreate) -> PurchaseOrderRead:
        """Cria um pedido em rascunho."""

    def confirm(self, user_id: UUID, order_id: UUID) -> PurchaseOrderRead:
        """Confirma o pedido e libera o recebimento."""


class SupabasePurchaseOrderRepository:
    _select = (
        "id,store_id,supplier_id,status,ordered_at,expected_delivery_date,notes,created_by,"
        "suppliers!inner(name),purchase_order_items!inner(id,product_id,package_option_id,"
        "ordered_packages,ordered_units,unit_price_snapshot,products!inner(name,sku))"
    )

    def __init__(self, client: Client):
        self.client = client

    def list_for_user(self, user_id: UUID, store_id: UUID) -> list[PurchaseOrderRead]:
        self._assert_store_access(user_id, store_id)
        response = (
            self.client.table("purchase_orders")
            .select(self._select)
            .eq("store_id", str(store_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [self._to_schema(row) for row in (response.data or [])]

    def create(self, user_id: UUID, payload: PurchaseOrderCreate) -> PurchaseOrderRead:
        self._assert_manager(user_id, payload.store_id)
        self._assert_supplier(payload.store_id, payload.supplier_id)
        order_id: UUID | None = None
        try:
            order_response = (
                self.client.table("purchase_orders")
                .insert(
                    {
                        "store_id": str(payload.store_id),
                        "supplier_id": str(payload.supplier_id),
                        "status": "draft",
                        "expected_delivery_date": payload.expected_delivery_date.isoformat()
                        if payload.expected_delivery_date
                        else None,
                        "notes": payload.notes,
                        "created_by": str(user_id),
                    }
                )
                .select("id")
                .single()
                .execute()
            )
            order_id = UUID(str(order_response.data["id"]))

            for item in payload.items:
                option = self._get_package_option(item.package_option_id)
                self._validate_option(option, item.product_id, payload.supplier_id, item.ordered_packages)
                item_response = (
                    self.client.table("purchase_order_items")
                    .insert(
                        {
                            "purchase_order_id": str(order_id),
                            "product_id": str(item.product_id),
                            "package_option_id": str(item.package_option_id),
                            "ordered_packages": item.ordered_packages,
                            "ordered_units": item.ordered_packages * int(option["units_per_package"]),
                            "unit_price_snapshot": option["package_price"],
                        }
                    )
                    .select("id")
                    .single()
                    .execute()
                )
                purchase_order_item_id = item_response.data["id"]
                if item.requisition_item_id is not None or item.manager_decision_item_id is not None:
                    if (item.requisition_item_id is None) == (item.manager_decision_item_id is None):
                        raise ValueError("Cada item deve ter apenas uma origem de solicitação.")
                    self.client.table("purchase_order_item_sources").insert(
                        {
                            "purchase_order_item_id": purchase_order_item_id,
                            "requisition_item_id": str(item.requisition_item_id)
                            if item.requisition_item_id
                            else None,
                            "manager_decision_item_id": str(item.manager_decision_item_id)
                            if item.manager_decision_item_id
                            else None,
                        }
                    ).execute()
        except Exception:
            if order_id is not None:
                self.client.table("purchase_orders").delete().eq("id", str(order_id)).execute()
            raise

        if order_id is None:
            raise PurchaseOrderNotFoundError("O pedido não foi criado.")
        return self._get(order_id)

    def confirm(self, user_id: UUID, order_id: UUID) -> PurchaseOrderRead:
        store_id = self._order_store(order_id)
        self._assert_manager(user_id, store_id)
        current = (
            self.client.table("purchase_orders")
            .select("id,status")
            .eq("id", str(order_id))
            .limit(1)
            .execute()
        )
        if not current.data:
            raise PurchaseOrderNotFoundError("O pedido não foi encontrado.")
        if current.data[0]["status"] != "draft":
            raise PurchaseOrderStateError("Somente pedidos em rascunho podem ser confirmados.")
        response = (
            self.client.table("purchase_orders")
            .update({"status": "awaiting_delivery", "ordered_at": datetime.now(timezone.utc).isoformat()})
            .eq("id", str(order_id))
            .eq("status", "draft")
            .select(self._select)
            .execute()
        )
        if not response.data:
            raise PurchaseOrderStateError("O pedido mudou de estado antes da confirmação.")
        return self._to_schema(response.data[0])

    def _get(self, order_id: UUID) -> PurchaseOrderRead:
        response = (
            self.client.table("purchase_orders")
            .select(self._select)
            .eq("id", str(order_id))
            .single()
            .execute()
        )
        if not response.data:
            raise PurchaseOrderNotFoundError("O pedido não foi encontrado.")
        return self._to_schema(response.data)

    def _order_store(self, order_id: UUID) -> UUID:
        response = (
            self.client.table("purchase_orders")
            .select("store_id")
            .eq("id", str(order_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            raise PurchaseOrderNotFoundError("O pedido não foi encontrado.")
        return UUID(str(response.data[0]["store_id"]))

    def _assert_supplier(self, store_id: UUID, supplier_id: UUID) -> None:
        response = (
            self.client.table("suppliers")
            .select("id")
            .eq("id", str(supplier_id))
            .eq("active", True)
            .limit(1)
            .execute()
        )
        if not response.data:
            raise ValueError("O fornecedor não existe ou está inativo.")

    def _get_package_option(self, option_id: UUID) -> dict:
        response = (
            self.client.table("product_package_options")
            .select("id,product_id,supplier_id,units_per_package,package_price,min_packages,active,valid_from,valid_to")
            .eq("id", str(option_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            raise ValueError("A opção de embalagem não foi encontrada.")
        return response.data[0]

    @staticmethod
    def _validate_option(option: dict, product_id: UUID, supplier_id: UUID, ordered_packages: int) -> None:
        if str(option["product_id"]) != str(product_id) or str(option["supplier_id"]) != str(supplier_id):
            raise ValueError("A opção de embalagem não pertence ao produto e fornecedor informados.")
        if not option["active"]:
            raise ValueError("A opção de embalagem está inativa.")
        today = datetime.now(timezone.utc).date()
        if option.get("valid_from") and date.fromisoformat(str(option["valid_from"])) > today:
            raise ValueError("A opção de embalagem ainda não está vigente.")
        if option.get("valid_to") and date.fromisoformat(str(option["valid_to"])) < today:
            raise ValueError("A opção de embalagem está expirada.")
        if ordered_packages < int(option["min_packages"]):
            raise ValueError("A quantidade de caixas está abaixo do mínimo do fornecedor.")

    def _assert_store_access(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .execute()
        )
        if not response.data:
            raise PurchaseOrderAuthorizationError("O usuário não possui acesso à loja informada.")

    def _assert_manager(self, user_id: UUID, store_id: UUID) -> None:
        response = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
            .eq("store_id", str(store_id))
            .execute()
        )
        for row in response.data or []:
            role = self._nested_dict(row.get("roles"))
            if role.get("slug") == "manager":
                return
        raise PurchaseOrderAuthorizationError("Somente gestores podem criar ou confirmar pedidos.")

    @classmethod
    def _to_schema(cls, row: dict) -> PurchaseOrderRead:
        supplier = cls._nested_dict(row.get("suppliers"))
        items = []
        for item in row.get("purchase_order_items") or []:
            product = cls._nested_dict(item.get("products"))
            items.append(
                PurchaseOrderItemRead(
                    id=item["id"],
                    product_id=item["product_id"],
                    package_option_id=item["package_option_id"],
                    product_name=product.get("name", "Produto"),
                    product_sku=product.get("sku", ""),
                    ordered_packages=item["ordered_packages"],
                    ordered_units=item["ordered_units"],
                    unit_price_snapshot=item["unit_price_snapshot"],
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
            created_by=row["created_by"],
            items=items,
        )

    @staticmethod
    def _nested_dict(value: object) -> dict:
        if isinstance(value, list):
            return value[0] if value and isinstance(value[0], dict) else {}
        return value if isinstance(value, dict) else {}
