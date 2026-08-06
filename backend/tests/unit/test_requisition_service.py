from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from src.schemas.requisitions import (
    ManagerDecisionCreate,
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

    def send(self, user_id, requisition_id):
        return RequisitionRead(
            id=requisition_id,
            store_id=uuid4(),
            created_by=user_id,
            status=RequisitionStatus.SENT,
            priority=RequisitionPriority.NORMAL,
            notes=None,
            sent_at=datetime.now(timezone.utc),
            decided_at=None,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            items=[],
        )

    def decide(self, user_id, requisition_id, payload):
        return self.send(user_id, requisition_id)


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


def test_service_delegates_send_to_repository():
    repository = FakeRequisitionRepository()
    user_id = uuid4()
    requisition_id = uuid4()

    result = RequisitionService(repository).send(user_id, requisition_id)

    assert result.id == requisition_id
    assert result.status == RequisitionStatus.SENT


def test_service_rejects_duplicate_decision_items():
    item_id = uuid4()
    payload = ManagerDecisionCreate(
        items=[
            {"requisition_item_id": item_id, "approved_units": 1},
            {
                "requisition_item_id": item_id,
                "approved_units": 0,
                "rejection_reason": "Duplicado",
            },
        ]
    )

    with pytest.raises(RequisitionValidationError, match="única vez"):
        RequisitionService(FakeRequisitionRepository()).decide(uuid4(), uuid4(), payload)
