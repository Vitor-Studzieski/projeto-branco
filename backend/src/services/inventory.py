"""Casos de uso da contagem mensal."""

from datetime import date
from typing import Optional
from uuid import UUID

from ..repositories.inventory import InventoryRepository
from ..schemas.inventory import (
    InventoryCountItemUpdate,
    InventoryCountOpen,
    InventoryCountRead,
)


class InventoryService:
    def __init__(self, repository: InventoryRepository):
        self.repository = repository

    def current(self, user_id: UUID, store_id: UUID) -> Optional[InventoryCountRead]:
        return self.repository.current(user_id, store_id)

    def open(self, user_id: UUID, store_id: UUID, reference_month: date) -> InventoryCountRead:
        return self.repository.open(
            user_id,
            InventoryCountOpen(store_id=store_id, reference_month=reference_month),
        )

    def update_item(
        self,
        user_id: UUID,
        count_id: UUID,
        product_id: UUID,
        payload: InventoryCountItemUpdate,
    ) -> InventoryCountRead:
        return self.repository.update_item(user_id, count_id, product_id, payload)

    def close(self, user_id: UUID, count_id: UUID, idempotency_key: str) -> InventoryCountRead:
        return self.repository.close(user_id, count_id, idempotency_key)
