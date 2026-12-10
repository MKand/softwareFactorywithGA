"""Rush orders: one test per acceptance criterion in specs/rush-orders/spec.md."""

import logging
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_store, today
from app.store import RUSH_DAILY_CAP, Store

OPS = {"X-Caller": "ops-console"}  # orders:write + orders:rush
PORTAL = {"X-Caller": "client-portal"}  # orders:write only
DAY = date(2026, 12, 8)


@pytest.fixture
def store():
    return Store.fresh()


@pytest.fixture
def client(store):
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[today] = lambda: DAY
    yield TestClient(app)
    app.dependency_overrides.clear()


def order(client, headers=OPS, **overrides):
    body = {"client_id": "c-alder", "sku": "BIKE-LIGHT", "quantity": 1} | overrides
    return client.post("/orders", json=body, headers=headers)


def test_ac1_authorized_caller_creates_rush_order(client, store):
    resp = order(client, rush=True)
    assert resp.status_code == 201
    body = resp.json()
    assert body["rush"] is True
    assert body["ship_date"] == DAY.isoformat()
    assert store.stock["dallas"]["BIKE-LIGHT"] == 299


def test_ac2_rush_status_visible_on_get(client):
    rush = order(client, rush=True).json()
    normal = order(client, headers=PORTAL).json()
    assert client.get(f"/orders/{rush['id']}").json()["rush"] is True
    assert client.get(f"/orders/{normal['id']}").json()["rush"] is False


def test_ac3_caller_without_rush_permission_is_rejected(client, store):
    resp = order(client, headers=PORTAL, rush=True)
    assert resp.status_code == 403
    assert store.orders == {}
    assert store.stock["dallas"]["BIKE-LIGHT"] == 300


@pytest.mark.parametrize("headers", [{}, {"X-Caller": "intruder"}])
def test_ac4_unauthenticated_caller_is_rejected(client, store, headers):
    assert order(client, headers=headers, rush=True).status_code == 401
    assert order(client, headers=headers).status_code == 401
    assert store.orders == {}


def test_ac5_logs_use_client_ids_only(client, caplog):
    with caplog.at_level(logging.INFO, logger="warehouse"):
        order(client, rush=True)
    assert "c-alder" in caplog.text
    assert "Alder Outdoor" not in caplog.text


def test_ac6_normal_orders_unchanged(client):
    resp = order(client, headers=PORTAL, client_id="c-kestrel", sku="TENT-2P", quantity=10)
    assert resp.status_code == 201
    assert resp.json()["rush"] is False
    assert resp.json()["warehouse"] == "dallas"
    assert order(client, headers=PORTAL, quantity=0).status_code == 422
    assert order(client, headers=PORTAL, quantity=1001).status_code == 422


def test_ac7_daily_rush_cap_is_20_percent_of_total_capacity(client, store):
    # D-1: 20% of (Dallas 1,200 + Reno 800) = 400 rush orders per day, both warehouses.
    assert RUSH_DAILY_CAP == 400
    for _ in range(RUSH_DAILY_CAP - 1):
        assert order(client, rush=True).status_code == 201
    assert order(client, rush=True).status_code == 201  # exactly at the cap
    over = order(client, rush=True)  # one over the cap
    assert over.status_code == 409
    assert store.rush_orders_on(DAY) == RUSH_DAILY_CAP
    # Normal orders are not displaced by the cap.
    assert order(client, headers=PORTAL).status_code == 201
