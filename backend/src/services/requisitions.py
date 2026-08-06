"""Casos de uso das solicitações de embalagens."""

from typing import Optional
from uuid import UUID

from ..repositories.requisitions import RequisitionRepository
from ..schemas.requisitions import ManagerDecisionCreate, RequisitionCreate, RequisitionRead


class RequisitionValidationError(ValueError):
    """Regra de domínio violada antes da persistência."""


class RequisitionService:
    def __init__(self, repository: RequisitionRepository):
        self.repository = repository

    def list_for_user(
        self, user_id: UUID, store_id: Optional[UUID] = None
    ) -> list[RequisitionRead]:
        return self.repository.list_for_user(user_id, store_id)

    def create(self, user_id: UUID, payload: RequisitionCreate) -> RequisitionRead:
        product_ids = [item.product_id for item in payload.items]
        if len(product_ids) != len(set(product_ids)):
            raise RequisitionValidationError(
                "Cada produto deve aparecer uma única vez na solicitação."
            )
        return self.repository.create(user_id, payload)

    def send(self, user_id: UUID, requisition_id: UUID) -> RequisitionRead:
        return self.repository.send(user_id, requisition_id)

    def decide(
        self,
        user_id: UUID,
        requisition_id: UUID,
        payload: ManagerDecisionCreate,
    ) -> RequisitionRead:
        item_ids = [item.requisition_item_id for item in payload.items]
        if len(item_ids) != len(set(item_ids)):
            raise RequisitionValidationError(
                "Cada item da solicitação deve aparecer uma única vez na decisão."
            )
        return self.repository.decide(user_id, requisition_id, payload)
