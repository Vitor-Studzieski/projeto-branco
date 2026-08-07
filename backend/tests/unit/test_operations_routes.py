from uuid import uuid4

from fastapi.testclient import TestClient

from src.main import app


def test_operations_routes_are_registered():
    paths = {route.path for route in app.routes}

    assert "/api/v1/users" in paths
    assert "/api/v1/users/{target_user_id}" in paths
    assert "/api/v1/inventory-counts" in paths
    assert "/api/v1/inventory-counts/current" in paths
    assert "/api/v1/inventory-counts/{count_id}/close" in paths
    assert "/api/v1/receiving/orders" in paths
    assert "/api/v1/receiving/receipts" in paths
    assert "/api/v1/purchase-orders" in paths
    assert "/api/v1/purchase-orders/{order_id}/confirm" in paths


def test_operations_routes_require_authentication():
    client = TestClient(app)

    assert client.get(f"/api/v1/users?store_id={uuid4()}").status_code == 401
    assert client.get(f"/api/v1/inventory-counts/current?store_id={uuid4()}").status_code == 401
    assert client.get(f"/api/v1/receiving/orders?store_id={uuid4()}").status_code == 401
    assert client.get(f"/api/v1/purchase-orders?store_id={uuid4()}").status_code == 401
    assert client.post(f"/api/v1/inventory-counts/{uuid4()}/close").status_code == 401
    assert client.post(
        "/api/v1/receiving/receipts",
        json={"purchase_order_id": str(uuid4()), "items": []},
    ).status_code == 401
