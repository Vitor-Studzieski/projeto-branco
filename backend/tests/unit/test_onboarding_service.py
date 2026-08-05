from uuid import uuid4

import pytest

from src.core.config import settings
from src.schemas.onboarding import (
    BootstrapRequest,
    BootstrapResult,
    InvalidSetupTokenError,
    SetupNotConfiguredError,
)
from src.services.onboarding import OnboardingService


class FakeOnboardingRepository:
    def __init__(self):
        self.payload = None

    def bootstrap(self, payload):
        self.payload = payload
        return BootstrapResult(
            user_id=uuid4(),
            store_id=uuid4(),
            email=payload.email,
            store_name=payload.store_name,
        )


def valid_payload():
    return BootstrapRequest(
        name="Gerente Inicial",
        email="gerente@example.com",
        password="senha-segura-123",
        store_name="Loja 1",
    )


def test_bootstrap_requires_server_token(monkeypatch):
    monkeypatch.setattr(settings, "initial_setup_token", "")

    with pytest.raises(SetupNotConfiguredError):
        OnboardingService(FakeOnboardingRepository()).bootstrap("token", valid_payload())


def test_bootstrap_rejects_invalid_token(monkeypatch):
    monkeypatch.setattr(settings, "initial_setup_token", "server-token")

    with pytest.raises(InvalidSetupTokenError):
        OnboardingService(FakeOnboardingRepository()).bootstrap("wrong", valid_payload())


def test_bootstrap_delegates_valid_request(monkeypatch):
    monkeypatch.setattr(settings, "initial_setup_token", "server-token")
    repository = FakeOnboardingRepository()
    payload = valid_payload()

    result = OnboardingService(repository).bootstrap("server-token", payload)

    assert result.email == payload.email
    assert repository.payload == payload
