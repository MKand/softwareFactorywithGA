"""In-memory data for the fictional warehouse service.

Two warehouses, a few clients and SKUs. Everything resets when the process
restarts. No external services.
"""

from __future__ import annotations

import itertools
import threading
from dataclasses import dataclass, field
from datetime import date

WAREHOUSES = ("dallas", "reno")

# Clients are fictional. Logs must use client IDs, never names.
CLIENTS = {
    "c-alder": "Alder Outdoor",
    "c-bluebell": "Bluebell Home",
    "c-kestrel": "Kestrel Bikes",
    "c-lumen": "Lumen Labs",
}

# Demo-only stand-in for authentication: caller ID -> permissions.
# Not real credentials. A real service would verify a signed token.
CALLERS = {
    "ops-console": {"orders:write", "orders:rush"},
    "client-portal": {"orders:write"},
    "reporting": set(),
}

INITIAL_STOCK = {
    "dallas": {"TENT-2P": 120, "BIKE-LIGHT": 300, "LAMP-DESK": 80},
    "reno": {"TENT-2P": 60, "BIKE-LIGHT": 150, "LAMP-DESK": 200},
}


@dataclass
class Order:
    id: str
    client_id: str
    sku: str
    quantity: int
    warehouse: str
    status: str
    ship_date: date


@dataclass
class Store:
    stock: dict[str, dict[str, int]] = field(default_factory=dict)
    orders: dict[str, Order] = field(default_factory=dict)
    _ids: itertools.count = field(default_factory=lambda: itertools.count(1))
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @classmethod
    def fresh(cls) -> "Store":
        return cls(stock={w: dict(skus) for w, skus in INITIAL_STOCK.items()})

    def place_order(self, client_id: str, sku: str, quantity: int, today: date) -> Order | None:
        """Reserve stock from the first warehouse that has enough. None if no stock."""
        with self._lock:
            for warehouse in WAREHOUSES:
                available = self.stock[warehouse].get(sku, 0)
                if available >= quantity:
                    self.stock[warehouse][sku] = available - quantity
                    order = Order(
                        id=f"o-{next(self._ids):05d}",
                        client_id=client_id,
                        sku=sku,
                        quantity=quantity,
                        warehouse=warehouse,
                        status="scheduled",
                        ship_date=today,
                    )
                    self.orders[order.id] = order
                    return order
        return None
