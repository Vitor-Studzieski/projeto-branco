"""Dependências compartilhadas das rotas v1."""

from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from ...integrations.supabase.client import (
    SupabaseConfigurationError,
    get_supabase_admin_client,
)
from ...repositories.catalog import CatalogRepository, SupabaseCatalogRepository
from ...repositories.inventory import InventoryRepository, SupabaseInventoryRepository
from ...repositories.purchase_orders import (
    PurchaseOrderRepository,
    SupabasePurchaseOrderRepository,
)
from ...repositories.receiving import ReceivingRepository, SupabaseReceivingRepository
from ...repositories.requisitions import (
    RequisitionRepository,
    SupabaseRequisitionRepository,
)
from ...repositories.users import SupabaseUserRepository, UserRepository
from ...services.catalog import CatalogService
from ...services.inventory import InventoryService
from ...services.purchase_orders import PurchaseOrderService
from ...services.receiving import ReceivingService
from ...services.requisitions import RequisitionService
from ...services.users import UserService

bearer_scheme = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    id: UUID
    email: Optional[str] = None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),  # noqa: B008
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação obrigatório.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        response = get_supabase_admin_client().auth.get_user(credentials.credentials)
        user = getattr(response, "user", None)
        if user is None:
            raise ValueError("Resposta sem usuário")
        return CurrentUser(id=UUID(str(user.id)), email=getattr(user, "email", None))
    except SupabaseConfigurationError:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação inválido ou expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_requisition_repository() -> RequisitionRepository:
    return SupabaseRequisitionRepository(get_supabase_admin_client())


def get_requisition_service(
    repository: RequisitionRepository = Depends(get_requisition_repository),  # noqa: B008
) -> RequisitionService:
    return RequisitionService(repository)


def get_catalog_repository() -> CatalogRepository:
    return SupabaseCatalogRepository(get_supabase_admin_client())


def get_catalog_service(
    repository: CatalogRepository = Depends(get_catalog_repository),  # noqa: B008
) -> CatalogService:
    return CatalogService(repository)


def get_user_repository() -> UserRepository:
    return SupabaseUserRepository(get_supabase_admin_client())


def get_user_service(
    repository: UserRepository = Depends(get_user_repository),  # noqa: B008
) -> UserService:
    return UserService(repository)


def get_inventory_repository() -> InventoryRepository:
    return SupabaseInventoryRepository(get_supabase_admin_client())


def get_inventory_service(
    repository: InventoryRepository = Depends(get_inventory_repository),  # noqa: B008
) -> InventoryService:
    return InventoryService(repository)


def get_receiving_repository() -> ReceivingRepository:
    return SupabaseReceivingRepository(get_supabase_admin_client())


def get_receiving_service(
    repository: ReceivingRepository = Depends(get_receiving_repository),  # noqa: B008
) -> ReceivingService:
    return ReceivingService(repository)


def get_purchase_order_repository() -> PurchaseOrderRepository:
    return SupabasePurchaseOrderRepository(get_supabase_admin_client())


def get_purchase_order_service(
    repository: PurchaseOrderRepository = Depends(get_purchase_order_repository),  # noqa: B008
) -> PurchaseOrderService:
    return PurchaseOrderService(repository)
