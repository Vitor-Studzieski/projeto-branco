"""Caso de uso protegido da configuração inicial."""

from __future__ import annotations

from hmac import compare_digest

from ..core.config import settings
from ..repositories.onboarding import OnboardingRepository
from ..schemas.onboarding import (
    BootstrapRequest,
    BootstrapResult,
    InvalidSetupTokenError,
    SetupNotConfiguredError,
)


class OnboardingService:
    def __init__(self, repository: OnboardingRepository):
        self.repository = repository

    def bootstrap(self, setup_token: str | None, payload: BootstrapRequest) -> BootstrapResult:
        configured_token = settings.initial_setup_token
        if not configured_token:
            raise SetupNotConfiguredError(
                "A configuração inicial não está habilitada no backend."
            )
        if not setup_token or not compare_digest(setup_token, configured_token):
            raise InvalidSetupTokenError("Token de configuração inicial inválido.")
        return self.repository.bootstrap(payload)
