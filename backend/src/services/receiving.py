"""Casos de uso do recebimento de pedidos."""

from uuid import UUID

from ..repositories.receiving import ReceivingRepository
from ..schemas.receiving import PurchaseOrderRead, ReceiptCreate, ReceiptRead


class ReceivingValidationError(ValueError):
    """Entrada de conferência inválida."""


class ReceivingService:
    def __init__(self, repository: ReceivingRepository):
        self.repository = repository

    def list_open_orders(self, user_id: UUID, store_id: UUID) -> list[PurchaseOrderRead]:
        return self.repository.list_open_orders(user_id, store_id)

    def register(self, user_id: UUID, payload: ReceiptCreate, idempotency_key: str) -> ReceiptRead:
        item_ids = [item.purchase_order_item_id for item in payload.items]
        if len(item_ids) != len(set(item_ids)):
            raise ReceivingValidationError("Cada item do pedido deve aparecer uma única vez.")
        if not any(item.received_units > 0 for item in payload.items):
            raise ReceivingValidationError("Informe pelo menos uma unidade recebida.")
        for item in payload.items:
            if item.accepted_units + item.damaged_units > item.received_units:
                raise ReceivingValidationError(
                    "Unidades aceitas e avariadas não podem superar o total recebido."
                )
        return self.repository.register(user_id, payload, idempotency_key)
