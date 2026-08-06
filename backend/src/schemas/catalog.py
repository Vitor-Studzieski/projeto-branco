"""Contratos do catálogo de produtos da loja."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_id: UUID
    sku: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=160)
    reorder_lead_time_days: int = Field(default=15, ge=0, le=365)
    safety_coverage_days: int = Field(default=7, ge=0, le=365)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    store_id: UUID
    sku: str
    name: str
    active: bool
    reorder_lead_time_days: int
    safety_coverage_days: int
    created_at: datetime
    updated_at: datetime
