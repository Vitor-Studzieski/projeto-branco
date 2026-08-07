"""Rotas autenticadas do recebimento de pedidos."""

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from ...repositories.receiving import (
    PurchaseOrderNotFoundError,
    ReceivingAuthorizationError,
    ReceivingStateError,
)
from ...schemas.receiving import PurchaseOrderRead, ReceiptCreate, ReceiptRead
from ...services.receiving import ReceivingService, ReceivingValidationError
from .dependencies import CurrentUser, get_current_user, get_receiving_service

router = APIRouter(prefix="/receiving", tags=["receiving"])


@router.get("/orders", response_model=list[PurchaseOrderRead])
def list_receiving_orders(
    store_id: UUID = Query(...),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: ReceivingService = Depends(get_receiving_service),  # noqa: B008
) -> list[PurchaseOrderRead]:
    try:
        return service.list_open_orders(current_user.id, store_id)
    except ReceivingAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("/receipts", response_model=ReceiptRead, status_code=status.HTTP_201_CREATED)
def register_receipt(
    payload: ReceiptCreate,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: ReceivingService = Depends(get_receiving_service),  # noqa: B008
) -> ReceiptRead:
    try:
        return service.register(current_user.id, payload, idempotency_key)
    except ReceivingAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except PurchaseOrderNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ReceivingStateError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except (ReceivingValidationError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
