from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.v1.dependencies import get_current_user, get_requisition_service
from src.api.v1.onboarding import get_onboarding_service
from src.core.config import settings
from src.main import app
from src.schemas.onboarding import BootstrapResponse


class FakeOnboardingService:
    def bootstrap(self, setup_token, payload):
        assert setup_token == "server-token"
        assert payload.email == "gerente@exemplo.com"
        return BootstrapResponse(
            user_id="00000000-0000-0000-0000-000000000001",
            store_id="00000000-0000-0000-0000-000000000002",
            email=payload.email,
            store_name=payload.store_name,
        )


def test_requisitions_require_authentication():
    response = TestClient(app).get("/api/v1/requisitions")

    assert response.status_code == 401
    assert response.json()["detail"] == "Token de autenticação obrigatório."


def test_requisitions_route_is_registered():
    paths = {route.path for route in app.routes}

    assert "/api/v1/requisitions" in paths
    assert "/api/v1/requisitions/{requisition_id}/send" in paths
    assert "/api/v1/requisitions/{requisition_id}/decision" in paths


def test_send_requisition_requires_authentication():
    response = TestClient(app).post(f"/api/v1/requisitions/{uuid4()}/send")

    assert response.status_code == 401


def test_decision_requires_authentication():
    response = TestClient(app).post(
        f"/api/v1/requisitions/{uuid4()}/decision",
        json={
            "items": [
                {
                    "requisition_item_id": str(uuid4()),
                    "approved_units": 0,
                    "rejection_reason": "Sem necessidade",
                }
            ]
        },
    )

    assert response.status_code == 401


def test_onboarding_route_creates_first_manager_through_system():
    app.dependency_overrides[get_onboarding_service] = lambda: FakeOnboardingService()

    response = TestClient(app).post(
        "/api/v1/onboarding/bootstrap",
        headers={"X-Initial-Setup-Token": "server-token"},
        json={
            "name": "Gerente Inicial",
            "email": "gerente@exemplo.com",
            "password": "senha-segura",
            "store_name": "Loja 1",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "gerente@exemplo.com"
    assert "password" not in response.json()


def test_api_allows_configured_frontend_origin():
    response = TestClient(app).options(
        "/api/v1/requisitions",
        headers={
            "Origin": settings.frontend_origin,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == settings.frontend_origin


def test_api_allows_initial_setup_header_for_public_bootstrap():
    response = TestClient(app).options(
        "/api/v1/onboarding/bootstrap",
        headers={
            "Origin": settings.frontend_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-initial-setup-token",
        },
    )

    assert response.status_code == 200
    assert "x-initial-setup-token" in response.headers["access-control-allow-headers"].lower()


def teardown_function():
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_requisition_service, None)
    app.dependency_overrides.pop(get_onboarding_service, None)
