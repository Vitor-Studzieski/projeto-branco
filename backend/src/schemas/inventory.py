"""Contratos da contagem mensal e do saldo de estoque."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InventoryCountOpen(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_id: UUID
    reference_month: date

    @field_validator("reference_month")
    @classmethod
    def require_first_day_of_month(cls, value: date) -> date:
        if value.day != 1:
            raise ValueError("A referência da contagem deve ser o primeiro dia do mês.")
        return value


class InventoryCountItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    counted_units: int = Field(ge=0)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class InventoryCountItemRead(BaseModel):
    id: UUID
    inventory_count_id: UUID
    product_id: UUID
    product_name: str
    product_sku: str
    current_stock_units: int
    counted_units: int
    counted_at: Optional[datetime] = None
    notes: Optional[str] = None


class InventoryCountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    store_id: UUID
    reference_month: date
    status: str
    opened_at: datetime
    closed_at: Optional[datetime] = None
    created_by: UUID
    items: list[InventoryCountItemRead]


class InventoryCountNotFoundError(LookupError):
    """Contagem não foi encontrada."""


class InventoryCountAuthorizationError(PermissionError):
    """Usuário não pode operar a contagem da loja."""


class InventoryCountStateError(ValueError):
    """Contagem não pode ser alterada no estado atual."""
