"""Contratos da primeira fatia da API: solicitações de embalagens."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt


class RequisitionPriority(str, Enum):
    NORMAL = "normal"
    URGENT = "urgent"


class RequisitionStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    PARTIALLY_APPROVED = "partially_approved"
    REJECTED = "rejected"
    CONVERTED_TO_ORDER = "converted_to_order"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class RequisitionItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: UUID
    requested_units: PositiveInt
    notes: Optional[str] = Field(default=None, max_length=1000)


class RequisitionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store_id: UUID
    priority: RequisitionPriority = RequisitionPriority.NORMAL
    notes: Optional[str] = Field(default=None, max_length=2000)
    items: list[RequisitionItemCreate] = Field(min_length=1, max_length=100)


class RequisitionItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    requested_units: PositiveInt
    notes: Optional[str] = None
    product_name: Optional[str] = None
    product_sku: Optional[str] = None


class ManagerDecisionItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requisition_item_id: UUID
    approved_units: NonNegativeInt
    rejection_reason: Optional[str] = Field(default=None, max_length=1000)


class ManagerDecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    justification: Optional[str] = Field(default=None, max_length=2000)
    items: list[ManagerDecisionItemCreate] = Field(min_length=1, max_length=100)


class RequisitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    store_id: UUID
    created_by: UUID
    status: RequisitionStatus
    priority: RequisitionPriority
    notes: Optional[str] = None
    sent_at: Optional[datetime] = None
    decided_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    items: list[RequisitionItemRead]
