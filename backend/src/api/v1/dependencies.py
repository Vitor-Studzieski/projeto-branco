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
from ...repositories.requisitions import (
    RequisitionRepository,
    SupabaseRequisitionRepository,
)
from ...services.catalog import CatalogService
from ...services.requisitions import RequisitionService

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
