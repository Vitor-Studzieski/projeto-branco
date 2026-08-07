"""Rotas autenticadas da contagem mensal."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from ...repositories.inventory import (
    InventoryCountAuthorizationError,
    InventoryCountNotFoundError,
    InventoryCountStateError,
)
from ...schemas.inventory import InventoryCountItemUpdate, InventoryCountOpen, InventoryCountRead
from ...services.inventory import InventoryService
from .dependencies import CurrentUser, get_current_user, get_inventory_service

router = APIRouter(prefix="/inventory-counts", tags=["inventory"])


@router.get("/current", response_model=Optional[InventoryCountRead])
def current_inventory_count(
    store_id: UUID = Query(...),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: InventoryService = Depends(get_inventory_service),  # noqa: B008
) -> Optional[InventoryCountRead]:
    try:
        return service.current(current_user.id, store_id)
    except InventoryCountAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("", response_model=InventoryCountRead, status_code=status.HTTP_201_CREATED)
def open_inventory_count(
    payload: InventoryCountOpen,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: InventoryService = Depends(get_inventory_service),  # noqa: B008
) -> InventoryCountRead:
    try:
        return service.open(current_user.id, payload.store_id, payload.reference_month)
    except InventoryCountAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InventoryCountStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/{count_id}/items/{product_id}", response_model=InventoryCountRead)
def update_inventory_item(
    count_id: UUID,
    product_id: UUID,
    payload: InventoryCountItemUpdate,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: InventoryService = Depends(get_inventory_service),  # noqa: B008
) -> InventoryCountRead:
    try:
        return service.update_item(current_user.id, count_id, product_id, payload)
    except InventoryCountAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InventoryCountNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InventoryCountStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/{count_id}/close", response_model=InventoryCountRead)
def close_inventory_count(
    count_id: UUID,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: InventoryService = Depends(get_inventory_service),  # noqa: B008
) -> InventoryCountRead:
    try:
        return service.close(current_user.id, count_id, idempotency_key)
    except InventoryCountAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InventoryCountNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InventoryCountStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
