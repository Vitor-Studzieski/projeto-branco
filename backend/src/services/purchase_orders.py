"""Casos de uso de pedidos de compra."""

from uuid import UUID

from ..repositories.purchase_orders import PurchaseOrderRepository
from ..schemas.purchase_orders import PurchaseOrderCreate, PurchaseOrderRead


class PurchaseOrderValidationError(ValueError):
    """Entrada de pedido inválida."""


class PurchaseOrderService:
    def __init__(self, repository: PurchaseOrderRepository):
        self.repository = repository

    def list_for_user(self, user_id: UUID, store_id: UUID) -> list[PurchaseOrderRead]:
        return self.repository.list_for_user(user_id, store_id)

    def create(self, user_id: UUID, payload: PurchaseOrderCreate) -> PurchaseOrderRead:
        item_ids = [(item.product_id, item.package_option_id) for item in payload.items]
        if len(item_ids) != len(set(item_ids)):
            raise PurchaseOrderValidationError("O mesmo produto e opção não podem se repetir no pedido.")
        for item in payload.items:
            if item.requisition_item_id is not None and item.manager_decision_item_id is not None:
                raise PurchaseOrderValidationError("Cada item deve ter apenas uma origem de solicitação.")
        return self.repository.create(user_id, payload)

    def confirm(self, user_id: UUID, order_id: UUID) -> PurchaseOrderRead:
        return self.repository.confirm(user_id, order_id)
