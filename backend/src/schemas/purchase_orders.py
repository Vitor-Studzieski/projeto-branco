"""Contratos de criação e confirmação de pedidos de compra."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, field_validator


class PurchaseOrderItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    package_option_id: UUID
    ordered_packages: PositiveInt
    requisition_item_id: Optional[UUID] = None
    manager_decision_item_id: Optional[UUID] = None


class PurchaseOrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_id: UUID
    supplier_id: UUID
    expected_delivery_date: Optional[date] = None
    notes: Optional[str] = Field(default=None, max_length=2000)
    items: list[PurchaseOrderItemCreate] = Field(min_length=1, max_length=100)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class PurchaseOrderItemRead(BaseModel):
    id: UUID
    product_id: UUID
    package_option_id: UUID
    product_name: str
    product_sku: str
    ordered_packages: PositiveInt
    ordered_units: PositiveInt
    unit_price_snapshot: float = Field(ge=0)


class PurchaseOrderRead(BaseModel):
    id: UUID
    store_id: UUID
    supplier_id: UUID
    supplier_name: str
    status: str
    ordered_at: Optional[datetime] = None
    expected_delivery_date: Optional[date] = None
    notes: Optional[str] = None
    created_by: UUID
    items: list[PurchaseOrderItemRead]


class PurchaseOrderAuthorizationError(PermissionError):
    """Usuário não pode operar pedidos da loja."""


class PurchaseOrderAlreadyExistsError(ValueError):
    """Pedido ou vínculo de origem já existe."""


class PurchaseOrderNotFoundError(LookupError):
    """Pedido não foi encontrado."""


class PurchaseOrderStateError(ValueError):
    """Pedido não pode avançar a partir do estado atual."""
