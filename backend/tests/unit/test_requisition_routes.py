from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.v1.dependencies import get_current_user, get_requisition_service
from src.core.config import settings
from src.main import app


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


def teardown_function():
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_requisition_service, None)
