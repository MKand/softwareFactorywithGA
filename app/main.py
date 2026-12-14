"""Fictional warehouse inventory service (Dallas and Reno).

Endpoints: GET /healthz, GET /stock, POST /orders, GET /orders/{id}.
"""

from __future__ import annotations

import logging
from datetime import date

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from app.store import CALLERS, CLIENTS, WAREHOUSES, Store

log = logging.getLogger("warehouse")

app = FastAPI(title="Warehouse service (demo)", version="0.1.0")
app.state.store = Store.fresh()


def get_store() -> Store:
    return app.state.store


def today() -> date:
    return date.today()


def require_caller(x_caller: str | None = Header(default=None)) -> set[str]:
    """Demo stand-in for authentication. Write endpoints need a known caller."""
    if x_caller is None or x_caller not in CALLERS:
        raise HTTPException(status_code=401, detail="Unknown or missing caller.")
    return CALLERS[x_caller]


class OrderIn(BaseModel):
    client_id: str
    sku: str
    quantity: int = Field(gt=0, le=1000)
    rush: bool = False


class OrderOut(BaseModel):
    id: str
    client_id: str
    sku: str
    quantity: int
    warehouse: str
    status: str
    ship_date: date
    rush: bool = False


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/stock")
def get_stock(warehouse: str | None = None, store: Store = Depends(get_store)) -> dict[str, dict[str, int]]:
    if warehouse is None:
        return store.stock
    if warehouse not in WAREHOUSES:
        raise HTTPException(status_code=404, detail=f"Unknown warehouse '{warehouse}'.")
    return {warehouse: store.stock[warehouse]}


@app.post("/orders", status_code=201, response_model=OrderOut)
def create_order(
    body: OrderIn,
    permissions: set[str] = Depends(require_caller),
    store: Store = Depends(get_store),
    day: date = Depends(today),
) -> OrderOut:
    if "orders:write" not in permissions:
        raise HTTPException(status_code=403, detail="Caller may not create orders.")
    if body.rush and "orders:rush" not in permissions:
        raise HTTPException(status_code=403, detail="Caller may not create rush orders.")
    if body.client_id not in CLIENTS:
        raise HTTPException(status_code=422, detail=f"Unknown client '{body.client_id}'.")
    if body.rush and store.rush_capacity_left(day) == 0:
        # D-1 caps rush orders at 20% of the day's total capacity. Overflow handling
        # (reject, next day, or downgrade) is still open (spec Q-3); until a person
        # pins it, the service rejects so no normal order is displaced.
        raise HTTPException(status_code=409, detail="Rush capacity for today is used up.")
    order = store.place_order(body.client_id, body.sku, body.quantity, day, rush=body.rush)
    if order is None:
        raise HTTPException(status_code=409, detail="Not enough stock in any warehouse.")
    log.info(
        "order %s created for client %s at %s (rush=%s)",
        order.id, order.client_id, order.warehouse, order.rush,
    )
    return OrderOut(**order.__dict__)


@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: str, store: Store = Depends(get_store)) -> OrderOut:
    order = store.orders.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found.")
    return OrderOut(**order.__dict__)
