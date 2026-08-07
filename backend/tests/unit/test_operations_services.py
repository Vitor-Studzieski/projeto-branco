from datetime import datetime, timezone
from uuid import uuid4

import pytest

from src.schemas.receiving import ReceiptCreate
from src.schemas.users import UserCreate, UserRole
from src.services.receiving import ReceivingService, ReceivingValidationError
from src.services.users import UserService


class FakeUserRepository:
    def __init__(self):
        self.created = None

    def list_for_manager(self, user_id, store_id):
        return []

    def create(self, user_id, payload):
        self.created = (user_id, payload)
        now = datetime.now(timezone.utc)
        return {
            "id": uuid4(),
            "store_id": payload.store_id,
            "email": payload.email,
            "name": payload.name,
            "active": True,
            "must_change_profile": True,
            "role": payload.role,
            "created_at": now,
            "updated_at": now,
        }

    def update(self, user_id, target_user_id, store_id, payload):
        raise AssertionError("não usado neste teste")


class FakeReceivingRepository:
    def register(self, user_id, payload, idempotency_key):
        return payload

    def list_open_orders(self, user_id, store_id):
        return []


def test_user_service_delegates_normalized_creation_payload():
    repository = FakeUserRepository()
    user_id = uuid4()
    payload = UserCreate(
        store_id=uuid4(),
        name="  Ana da Cozinha ",
        email=" ANA@EXEMPLO.COM ",
        password="senha-segura",
        role=UserRole.KITCHEN,
    )

    UserService(repository).create(user_id, payload)

    assert repository.created[0] == user_id
    assert repository.created[1].name == "Ana da Cozinha"
    assert repository.created[1].email == "ana@exemplo.com"


def test_receiving_service_rejects_duplicate_items():
    item_id = uuid4()
    payload = ReceiptCreate(
        purchase_order_id=uuid4(),
        items=[
            {
                "purchase_order_item_id": item_id,
                "received_units": 3,
                "accepted_units": 3,
            },
            {
                "purchase_order_item_id": item_id,
                "received_units": 1,
                "accepted_units": 1,
            },
        ],
    )

    with pytest.raises(ReceivingValidationError, match="única vez"):
        ReceivingService(FakeReceivingRepository()).register(uuid4(), payload, "key-1")


def test_receiving_service_rejects_received_without_positive_units():
    payload = ReceiptCreate(
        purchase_order_id=uuid4(),
        items=[
            {
                "purchase_order_item_id": uuid4(),
                "received_units": 0,
                "accepted_units": 0,
            }
        ],
    )

    with pytest.raises(ReceivingValidationError, match="pelo menos uma"):
        ReceivingService(FakeReceivingRepository()).register(uuid4(), payload, "key-2")
