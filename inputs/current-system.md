Source: this repository (README.md, AGENTS.md, app/main.py, app/store.py), main branch.

# Current system: warehouse service

A small FastAPI service for a fictional client with two warehouses, `dallas` and `reno`. All data is in memory (`app/store.py`) and resets when the process restarts.

## Endpoints (app/main.py)

- `GET /healthz`: returns `200` `{"status": "ok"}`.
- `GET /stock`: returns stock per warehouse and SKU. Optional query parameter `warehouse`; an unknown warehouse returns `404` (`Unknown warehouse '<name>'.`).
- `POST /orders`: creates an order.
  - Request (`OrderIn`): `client_id: str`, `sku: str`, `quantity: int` with `gt=0, le=1000` (out of range returns `422`).
  - Authentication: header `X-Caller` must be a key of `CALLERS`; missing or unknown returns `401` (`Unknown or missing caller.`).
  - Authorization: the caller needs `orders:write`, else `403` (`Caller may not create orders.`).
  - Unknown `client_id` returns `422` (`Unknown client '<id>'.`).
  - Stock: reserved from the first warehouse in the order `dallas`, then `reno`, that has enough; if none has enough, `409` (`Not enough stock in any warehouse.`).
  - Response `201` (`OrderOut`): `id`, `client_id`, `sku`, `quantity`, `warehouse`, `status` (always `scheduled`), `ship_date` (the current day).
  - Logging: `order <id> created for client <client_id> at <warehouse>`; logs use client IDs, not names.
- `GET /orders/{order_id}`: returns the order (`200`, `OrderOut`) or `404` (`Order '<order_id>' not found.`).

## Data (app/store.py)

- `WAREHOUSES = ("dallas", "reno")`.
- `CLIENTS`: `c-alder` (Alder Outdoor), `c-bluebell` (Bluebell Home), `c-kestrel` (Kestrel Bikes), `c-lumen` (Lumen Labs).
- `CALLERS` (demo stand-in for authentication): `ops-console` has `orders:write` and `orders:rush`; `client-portal` has `orders:write`; `reporting` has no permissions.
- Orders have no priority or rush concept today, and there is no capacity or shift model: every order is scheduled for the current day.
