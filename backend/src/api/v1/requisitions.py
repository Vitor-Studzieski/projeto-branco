"""Rotas de solicitações de embalagens."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ...schemas.requisitions import RequisitionCreate, RequisitionRead
from ...services.requisitions import RequisitionService, RequisitionValidationError
from .dependencies import CurrentUser, get_current_user, get_requisition_service

router = APIRouter(prefix="/requisitions", tags=["requisitions"])


@router.get("", response_model=list[RequisitionRead])
def list_requisitions(
    store_id: Optional[UUID] = Query(default=None),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: RequisitionService = Depends(get_requisition_service),  # noqa: B008
) -> list[RequisitionRead]:
    return service.list_for_user(current_user.id, store_id)


@router.post("", response_model=RequisitionRead, status_code=status.HTTP_201_CREATED)
def create_requisition(
    payload: RequisitionCreate,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: RequisitionService = Depends(get_requisition_service),  # noqa: B008
) -> RequisitionRead:
    try:
        return service.create(current_user.id, payload)
    except RequisitionValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
