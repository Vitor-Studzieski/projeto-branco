"""Rotas de solicitações de embalagens."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ...repositories.requisitions import (
    RequisitionAuthorizationError,
    RequisitionNotFoundError,
    RequisitionStateError,
)
from ...schemas.requisitions import ManagerDecisionCreate, RequisitionCreate, RequisitionRead
from ...services.requisitions import RequisitionService, RequisitionValidationError
from .dependencies import CurrentUser, get_current_user, get_requisition_service

router = APIRouter(prefix="/requisitions", tags=["requisitions"])


@router.get("", response_model=list[RequisitionRead])
def list_requisitions(
    store_id: Optional[UUID] = Query(default=None),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: RequisitionService = Depends(get_requisition_service),  # noqa: B008
) -> list[RequisitionRead]:
    try:
        return service.list_for_user(current_user.id, store_id)
    except RequisitionAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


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


@router.post("/{requisition_id}/send", response_model=RequisitionRead)
def send_requisition(
    requisition_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: RequisitionService = Depends(get_requisition_service),  # noqa: B008
) -> RequisitionRead:
    try:
        return service.send(current_user.id, requisition_id)
    except RequisitionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RequisitionStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except (RequisitionValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post("/{requisition_id}/decision", response_model=RequisitionRead)
def decide_requisition(
    requisition_id: UUID,
    payload: ManagerDecisionCreate,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: RequisitionService = Depends(get_requisition_service),  # noqa: B008
) -> RequisitionRead:
    try:
        return service.decide(current_user.id, requisition_id, payload)
    except RequisitionAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except RequisitionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RequisitionStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
