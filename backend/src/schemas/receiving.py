"""Contratos de pedidos de compra e conferência do recebimento."""

from datetime import date, datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, field_validator


class PurchaseOrderStatus(str, Enum):
    AWAITING_DELIVERY = "awaiting_delivery"
    PARTIALLY_RECEIVED = "partially_received"
    OVERDUE = "overdue"
    RECEIVED = "received"
    CLOSED_WITH_DIVERGENCE = "closed_with_divergence"


class PurchaseOrderItemRead(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    product_sku: str
    ordered_units: PositiveInt
    received_units: NonNegativeInt
    accepted_units: NonNegativeInt
    damaged_units: NonNegativeInt
    remaining_units: NonNegativeInt


class PurchaseOrderRead(BaseModel):
    id: UUID
    store_id: UUID
    supplier_id: UUID
    supplier_name: str
    status: PurchaseOrderStatus
    ordered_at: Optional[datetime] = None
    expected_delivery_date: Optional[date] = None
    notes: Optional[str] = None
    items: list[PurchaseOrderItemRead]


class ReceiptItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purchase_order_item_id: UUID
    received_units: NonNegativeInt
    accepted_units: NonNegativeInt
    damaged_units: NonNegativeInt = 0
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class ReceiptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purchase_order_id: UUID
    notes: Optional[str] = Field(default=None, max_length=1000)
    items: list[ReceiptItemCreate] = Field(min_length=1, max_length=100)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class ReceiptItemRead(BaseModel):
    id: UUID
    purchase_order_item_id: UUID
    received_units: NonNegativeInt
    accepted_units: NonNegativeInt
    damaged_units: NonNegativeInt
    notes: Optional[str] = None


class ReceiptRead(BaseModel):
    id: UUID
    purchase_order_id: UUID
    received_by: UUID
    received_at: datetime
    notes: Optional[str] = None
    items: list[ReceiptItemRead]


class ReceivingAuthorizationError(PermissionError):
    """Usuário não pode operar o recebimento da loja."""


class PurchaseOrderNotFoundError(LookupError):
    """Pedido não encontrado ou não está disponível para recebimento."""


class ReceivingStateError(ValueError):
    """Conferência não pode ser aplicada ao pedido no estado atual."""
