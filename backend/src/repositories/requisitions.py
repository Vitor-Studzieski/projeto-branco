"""Repositório Supabase para solicitações de embalagens."""

from datetime import datetime, timezone
from typing import Optional, Protocol
from uuid import UUID

from supabase import Client

from ..schemas.requisitions import (
    ManagerDecisionCreate,
    RequisitionCreate,
    RequisitionItemRead,
    RequisitionRead,
)


class RequisitionRepository(Protocol):
    def list_for_user(
        self, user_id: UUID, store_id: Optional[UUID] = None
    ) -> list[RequisitionRead]:
        """Lista solicitações criadas pelo usuário autenticado."""

    def create(
        self, user_id: UUID, payload: RequisitionCreate
    ) -> RequisitionRead:
        """Cria uma solicitação e seus itens de forma atômica."""

    def send(self, user_id: UUID, requisition_id: UUID) -> RequisitionRead:
        """Envia uma solicitação em rascunho de forma condicional."""

    def decide(
        self,
        user_id: UUID,
        requisition_id: UUID,
        payload: ManagerDecisionCreate,
    ) -> RequisitionRead:
        """Registra uma decisão completa do gestor."""


class RequisitionNotFoundError(LookupError):
    """Solicitação criada não foi encontrada após a operação de escrita."""


class RequisitionStateError(ValueError):
    """Solicitação não pode avançar a partir do estado atual."""


class RequisitionAuthorizationError(PermissionError):
    """Usuário não possui permissão para a solicitação."""


class SupabaseRequisitionRepository:
    """Implementação que usa a RPC transacional da migration inicial."""

    _select = (
        "id,store_id,created_by,status,priority,notes,sent_at,decided_at,"
        "created_at,updated_at,requisition_items(id,product_id,requested_units,notes,products(name,sku))"
    )

    def __init__(self, client: Client):
        self.client = client

    def list_for_user(
        self, user_id: UUID, store_id: Optional[UUID] = None
    ) -> list[RequisitionRead]:
        memberships = self._memberships(user_id, store_id)
        if not memberships:
            raise RequisitionAuthorizationError("O usuário não possui acesso à loja informada.")

        rows: list[dict] = []
        for membership in memberships:
            query = (
                self.client.table("requisitions")
                .select(self._select)
                .eq("store_id", membership["store_id"])
            )
            role_slugs = self._role_slugs(membership)
            if "manager" not in role_slugs:
                query = query.eq("created_by", str(user_id))
            response = query.order("created_at", desc=True).execute()
            rows.extend(response.data or [])

        rows.sort(key=lambda row: row["created_at"], reverse=True)
        return [self._to_schema(row) for row in rows]

    def create(self, user_id: UUID, payload: RequisitionCreate) -> RequisitionRead:
        response = self.client.rpc(
            "create_requisition",
            {
                "p_store_id": str(payload.store_id),
                "p_created_by": str(user_id),
                "p_priority": payload.priority.value,
                "p_notes": payload.notes,
                "p_items": [item.model_dump(mode="json") for item in payload.items],
            },
        ).execute()

        rows = response.data or []
        created_row = rows[0] if isinstance(rows, list) else rows
        created_id = created_row.get("id") if isinstance(created_row, dict) else None
        if not created_id:
            raise RequisitionNotFoundError("A RPC não retornou a solicitação criada.")

        detail = (
            self.client.table("requisitions")
            .select(self._select)
            .eq("id", str(created_id))
            .eq("created_by", str(user_id))
            .single()
            .execute()
        )
        if not detail.data:
            raise RequisitionNotFoundError("A solicitação criada não foi encontrada.")
        return self._to_schema(detail.data)

    def send(self, user_id: UUID, requisition_id: UUID) -> RequisitionRead:
        current = (
            self.client.table("requisitions")
            .select("id,status")
            .eq("id", str(requisition_id))
            .eq("created_by", str(user_id))
            .limit(1)
            .execute()
        )
        current_rows = current.data or []
        if not current_rows:
            raise RequisitionNotFoundError("A solicitação não foi encontrada.")
        if current_rows[0]["status"] != "draft":
            raise RequisitionStateError("Somente solicitações em rascunho podem ser enviadas.")

        items = (
            self.client.table("requisition_items")
            .select("id")
            .eq("requisition_id", str(requisition_id))
            .limit(1)
            .execute()
        )
        if not items.data:
            raise ValueError("A solicitação precisa ter pelo menos um item.")

        response = (
            self.client.table("requisitions")
            .update({"status": "sent", "sent_at": datetime.now(timezone.utc).isoformat()})
            .eq("id", str(requisition_id))
            .eq("created_by", str(user_id))
            .eq("status", "draft")
            .select(self._select)
            .execute()
        )
        rows = response.data or []
        if not rows:
            raise RequisitionStateError(
                "A solicitação mudou de estado antes do envio. Atualize a tela e tente novamente."
            )
        return self._to_schema(rows[0])

    def decide(
        self,
        user_id: UUID,
        requisition_id: UUID,
        payload: ManagerDecisionCreate,
    ) -> RequisitionRead:
        try:
            response = self.client.rpc(
                "decide_requisition",
                {
                    "p_requisition_id": str(requisition_id),
                    "p_decided_by": str(user_id),
                    "p_justification": payload.justification,
                    "p_items": [item.model_dump(mode="json") for item in payload.items],
                },
            ).execute()
        except Exception as exc:
            message = str(exc).lower()
            if "42501" in message or "gestores" in message:
                raise RequisitionAuthorizationError(str(exc)) from exc
            if "p0002" in message or "não foi encontrada" in message:
                raise RequisitionNotFoundError(str(exc)) from exc
            if "55000" in message or "não está disponível" in message:
                raise RequisitionStateError(str(exc)) from exc
            if "22023" in message or "decisão" in message or "quantidade" in message:
                raise ValueError(str(exc)) from exc
            raise

        rows = response.data or []
        decided_row = rows[0] if isinstance(rows, list) else rows
        decided_id = decided_row.get("id") if isinstance(decided_row, dict) else None
        if not decided_id:
            raise RequisitionNotFoundError("A RPC não retornou a solicitação decidida.")

        detail = (
            self.client.table("requisitions")
            .select(self._select)
            .eq("id", str(decided_id))
            .single()
            .execute()
        )
        if not detail.data:
            raise RequisitionNotFoundError("A solicitação decidida não foi encontrada.")
        return self._to_schema(detail.data)

    def _memberships(self, user_id: UUID, store_id: Optional[UUID]) -> list[dict]:
        query = (
            self.client.table("user_store_roles")
            .select("store_id,roles!inner(slug)")
            .eq("user_id", str(user_id))
        )
        if store_id is not None:
            query = query.eq("store_id", str(store_id))
        return query.execute().data or []

    @staticmethod
    def _role_slugs(membership: dict) -> set[str]:
        roles = membership.get("roles")
        if isinstance(roles, list):
            return {role["slug"] for role in roles if isinstance(role, dict) and role.get("slug")}
        if isinstance(roles, dict) and roles.get("slug"):
            return {roles["slug"]}
        return set()

    @staticmethod
    def _to_schema(row: dict) -> RequisitionRead:
        items = []
        for item in row.get("requisition_items") or []:
            products = item.get("products")
            product = products[0] if isinstance(products, list) and products else products
            items.append(
                RequisitionItemRead(
                    id=item["id"],
                    product_id=item["product_id"],
                    requested_units=item["requested_units"],
                    notes=item.get("notes"),
                    product_name=product.get("name") if isinstance(product, dict) else None,
                    product_sku=product.get("sku") if isinstance(product, dict) else None,
                )
            )
        return RequisitionRead(
            id=row["id"],
            store_id=row["store_id"],
            created_by=row["created_by"],
            status=row["status"],
            priority=row["priority"],
            notes=row.get("notes"),
            sent_at=row.get("sent_at"),
            decided_at=row.get("decided_at"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            items=items,
        )
