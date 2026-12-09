"""Tests for the warehouse service endpoints."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_store, today
from app.store import Store

WRITER = {"X-Caller": "client-portal"}


@pytest.fixture
def client():
    store = Store.fresh()
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[today] = lambda: date(2026, 12, 8)
    yield TestClient(app)
    app.dependency_overrides.clear()


def order(client, headers=WRITER, **overrides):
    body = {"client_id": "c-kestrel", "sku": "TENT-2P", "quantity": 10} | overrides
    return client.post("/orders", json=body, headers=headers)


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_stock_lists_both_warehouses(client):
    stock = client.get("/stock").json()
    assert set(stock) == {"dallas", "reno"}
    assert stock["dallas"]["TENT-2P"] == 120


def test_stock_for_one_warehouse(client):
    assert client.get("/stock", params={"warehouse": "reno"}).json() == {
        "reno": {"TENT-2P": 60, "BIKE-LIGHT": 150, "LAMP-DESK": 200}
    }


def test_stock_unknown_warehouse_is_404(client):
    assert client.get("/stock", params={"warehouse": "austin"}).status_code == 404


def test_create_order_reserves_stock(client):
    resp = order(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["warehouse"] == "dallas"
    assert body["status"] == "scheduled"
    assert body["ship_date"] == "2026-12-08"
    assert client.get("/stock").json()["dallas"]["TENT-2P"] == 110


def test_order_falls_back_to_reno_when_dallas_is_short(client):
    resp = order(client, quantity=50, sku="LAMP-DESK", client_id="c-lumen")
    assert resp.status_code == 201
    assert resp.json()["warehouse"] == "dallas"
    resp = order(client, quantity=100, sku="LAMP-DESK", client_id="c-lumen")
    assert resp.json()["warehouse"] == "reno"


def test_not_enough_stock_is_409(client):
    assert order(client, quantity=1000).status_code == 409


def test_get_order_round_trip(client):
    created = order(client).json()
    assert client.get(f"/orders/{created['id']}").json() == created


def test_get_unknown_order_is_404(client):
    assert client.get("/orders/o-99999").status_code == 404


def test_write_requires_known_caller(client):
    assert order(client, headers={}).status_code == 401
    assert order(client, headers={"X-Caller": "stranger"}).status_code == 401


def test_caller_without_write_permission_is_403(client):
    assert order(client, headers={"X-Caller": "reporting"}).status_code == 403


def test_unknown_client_is_422(client):
    assert order(client, client_id="c-nobody").status_code == 422


def test_quantity_must_be_positive(client):
    assert order(client, quantity=0).status_code == 422
