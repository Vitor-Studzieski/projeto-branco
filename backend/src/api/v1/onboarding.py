"""Rotas do primeiro provisionamento da aplicação."""

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status

from ...integrations.supabase.client import get_supabase_admin_client
from ...repositories.onboarding import SupabaseOnboardingRepository
from ...schemas.onboarding import (
    BootstrapAlreadyCompletedError,
    BootstrapRequest,
    BootstrapResponse,
    InvalidSetupTokenError,
    SetupNotConfiguredError,
)
from ...services.onboarding import OnboardingService

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


def get_onboarding_service() -> OnboardingService:
    return OnboardingService(SupabaseOnboardingRepository(get_supabase_admin_client()))


@router.post("/bootstrap", response_model=BootstrapResponse, status_code=status.HTTP_201_CREATED)
def bootstrap_first_manager(
    payload: BootstrapRequest,
    setup_token: Optional[str] = Header(default=None, alias="X-Initial-Setup-Token"),
    service: OnboardingService = Depends(get_onboarding_service),  # noqa: B008
) -> BootstrapResponse:
    try:
        return service.bootstrap(setup_token, payload)
    except SetupNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except InvalidSetupTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except BootstrapAlreadyCompletedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
