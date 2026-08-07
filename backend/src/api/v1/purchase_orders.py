"""Rotas autenticadas de pedidos de compra."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ...repositories.purchase_orders import (
    PurchaseOrderAuthorizationError,
    PurchaseOrderNotFoundError,
    PurchaseOrderStateError,
)
from ...schemas.purchase_orders import PurchaseOrderCreate, PurchaseOrderRead
from ...services.purchase_orders import PurchaseOrderService, PurchaseOrderValidationError
from .dependencies import CurrentUser, get_current_user, get_purchase_order_service

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])


@router.get("", response_model=list[PurchaseOrderRead])
def list_purchase_orders(
    store_id: UUID = Query(...),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: PurchaseOrderService = Depends(get_purchase_order_service),  # noqa: B008
) -> list[PurchaseOrderRead]:
    try:
        return service.list_for_user(current_user.id, store_id)
    except PurchaseOrderAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("", response_model=PurchaseOrderRead, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: PurchaseOrderService = Depends(get_purchase_order_service),  # noqa: B008
) -> PurchaseOrderRead:
    try:
        return service.create(current_user.id, payload)
    except PurchaseOrderAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PurchaseOrderValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/{order_id}/confirm", response_model=PurchaseOrderRead)
def confirm_purchase_order(
    order_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: PurchaseOrderService = Depends(get_purchase_order_service),  # noqa: B008
) -> PurchaseOrderRead:
    try:
        return service.confirm(current_user.id, order_id)
    except PurchaseOrderAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PurchaseOrderNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PurchaseOrderStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
