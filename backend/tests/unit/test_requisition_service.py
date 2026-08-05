from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from src.schemas.requisitions import (
    RequisitionCreate,
    RequisitionItemRead,
    RequisitionPriority,
    RequisitionRead,
    RequisitionStatus,
)
from src.services.requisitions import RequisitionService, RequisitionValidationError


class FakeRequisitionRepository:
    def __init__(self):
        self.created = None

    def list_for_user(self, user_id, store_id=None):
        return []

    def create(self, user_id, payload):
        self.created = (user_id, payload)
        now = datetime.now(timezone.utc)
        return RequisitionRead(
            id=uuid4(),
            store_id=payload.store_id,
            created_by=user_id,
            status=RequisitionStatus.DRAFT,
            priority=payload.priority,
            notes=payload.notes,
            created_at=now,
            updated_at=now,
            items=[
                RequisitionItemRead(
                    id=uuid4(),
                    product_id=payload.items[0].product_id,
                    requested_units=payload.items[0].requested_units,
                    notes=payload.items[0].notes,
                )
            ],
        )


def test_service_rejects_duplicate_products():
    product_id = uuid4()
    payload = RequisitionCreate(
        store_id=uuid4(),
        priority=RequisitionPriority.URGENT,
        items=[
            {"product_id": product_id, "requested_units": 10},
            {"product_id": product_id, "requested_units": 5},
        ],
    )

    with pytest.raises(RequisitionValidationError):
        RequisitionService(FakeRequisitionRepository()).create(uuid4(), payload)


def test_service_delegates_valid_requisition_to_repository():
    repository = FakeRequisitionRepository()
    user_id = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
    payload = RequisitionCreate(
        store_id=uuid4(),
        items=[{"product_id": uuid4(), "requested_units": 10}],
    )

    result = RequisitionService(repository).create(user_id, payload)

    assert result.created_by == user_id
    assert repository.created == (user_id, payload)
