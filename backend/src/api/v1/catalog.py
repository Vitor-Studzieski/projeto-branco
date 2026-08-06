"""Rotas autenticadas do catálogo de produtos."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ...repositories.catalog import CatalogAuthorizationError, ProductAlreadyExistsError
from ...schemas.catalog import ProductCreate, ProductRead
from ...services.catalog import CatalogService, CatalogValidationError
from .dependencies import CurrentUser, get_catalog_service, get_current_user

router = APIRouter(prefix="/products", tags=["catalog"])


@router.get("", response_model=list[ProductRead])
def list_products(
    store_id: UUID = Query(...),  # noqa: B008
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: CatalogService = Depends(get_catalog_service),  # noqa: B008
) -> list[ProductRead]:
    try:
        return service.list_products(current_user.id, store_id)
    except CatalogAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    current_user: CurrentUser = Depends(get_current_user),  # noqa: B008
    service: CatalogService = Depends(get_catalog_service),  # noqa: B008
) -> ProductRead:
    try:
        return service.create_product(current_user.id, payload)
    except CatalogAuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ProductAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except CatalogValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
