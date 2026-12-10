# Spec: Rush orders

## Outcome

Authorized callers can mark warehouse orders as `rush` so they are prioritized ahead of normal orders from whichever warehouse (`dallas` or `reno`) has stock, while exposing rush status on `GET /orders/{order_id}`. Server-side permission, logging, and operations-approved capacity rules protect both rush same-day fulfillment and other clients' delivery SLAs.

## Success metrics

- Reduce missed same-day rush cut-offs for Alder Outdoor from the baseline of 31 missed out of 120 rush orders in a week [inputs/ticket.md].
- Restore Kestrel Bikes' on-time shipping rate from 94% back to at least their 98% within 2 business days contract SLA [inputs/support-notes.md].
- Reduce late-delivery complaints from non-Alder clients from the baseline of 18 complaints in the last 30 days, with zero mid-size client churn (Bluebell Home, Kestrel Bikes, Lumen Labs) attributed to campaign queue-jumping [inputs/support-notes.md].

## Constraints

- C-1: Orders marked as `rush` must be prioritized to ship before normal orders from whichever warehouse (`dallas` or `reno`) has sufficient stock, subject to any operations-approved capacity limit [inputs/ticket.md] [inputs/current-system.md].
- C-2: Rush orders placed before 14:00 local warehouse time are targeted to ship the same day, subject to warehouse shift availability and capacity rules [inputs/ticket.md] [inputs/ops-capacity.md].
- C-3: `GET /orders/{order_id}` must include the order's rush status in its response [inputs/ticket.md] [inputs/current-system.md].
- C-4: Every endpoint that changes data (`POST`, `PUT`, `PATCH`, `DELETE`), including `POST /orders`, must require an authenticated caller (`X-Caller` in `CALLERS`) [inputs/security-policy.md] [inputs/current-system.md].
- C-5: Only callers with the `orders:rush` permission may mark an order as rush; callers lacking `orders:rush` (such as `client-portal`, which only has `orders:write`) must be rejected with HTTP 403 [inputs/security-policy.md] [inputs/current-system.md].
- C-6: Logs must not contain client names or delivery addresses; logs must use client IDs (such as `c-alder`) [inputs/security-policy.md] [inputs/current-system.md].
- C-7: Every rush priority, permission, cut-off, and capacity rule must be enforced on the server, never only in a client application [inputs/security-policy.md].
- C-8: Changes to priority or capacity rules require sign-off from the operations lead [inputs/security-policy.md].
- C-9: Normal (non-rush) orders and existing unchanged endpoints (`GET /healthz`, `GET /stock`, normal `POST /orders` with `orders:write`, stock reservation across `dallas` then `reno`, `quantity` > 0 and <= 1000) must continue to work as today [inputs/current-system.md].
- C-10: Rush scheduling must account for physical warehouse capacity (Dallas: 2 shifts x 600 = 1,200 orders/day; Reno: 1 shift x 800 = 800 orders/day; 2,000 orders/day total; ~85% utilized on normal days and >95% on peak days) and avoid displacing other clients' orders below contract SLAs (such as Kestrel Bikes' 98% within 2 business days) once operations pins the capacity rule [inputs/ops-capacity.md] [inputs/support-notes.md].
- C-11: Rush orders may use at most 20% of each day's total shipping capacity across both warehouses [D-1].

## Edge cases

- E-1: Authenticated caller with `orders:write` but without `orders:rush` (e.g., `client-portal`) submits a rush order -> Server rejects the request with HTTP 403 and does not reserve stock or create the order [inputs/security-policy.md] [inputs/current-system.md].
- E-2: Request to `POST /orders` has a missing or unknown `X-Caller` header -> Server rejects the request with HTTP 401 [inputs/security-policy.md] [inputs/current-system.md].
- E-3: Rush order requests a SKU and quantity that neither `dallas` nor `reno` has enough stock to fulfill -> Server rejects the request with HTTP 409 ("Not enough stock in any warehouse.") without mutating stock [inputs/current-system.md] [inputs/ticket.md].
- E-4: Rush order cannot be filled by `dallas` due to insufficient stock, but `reno` has sufficient stock -> Server reserves stock from `reno` and applies Reno's local warehouse time, single-shift schedule, and capacity rules [inputs/ticket.md] [inputs/ops-capacity.md] [inputs/current-system.md].
- E-5: Rush order is placed at or after 14:00 local warehouse time, or misses Reno's single shift (Reno has no second shift) -> Server must not schedule it for an already-missed shift; exact fallback behavior (reject, next-day rush, or downgrade to normal) awaits open questions Q-4 and Q-5 [inputs/ticket.md] [inputs/ops-capacity.md].
- E-6: Peak-day rush volume (up to 400 rush orders/day when warehouses exceed 95% daily capacity) reaches the rush capacity limit -> Server enforces the operations-approved rush capacity limit (handling awaits Q-1, Q-2, and Q-3) so other clients' shift orders are not unboundedly displaced [inputs/ticket.md] [inputs/ops-capacity.md] [inputs/support-notes.md].

## Acceptance criteria

### AC-1: Authorized caller creates a rush order before 14:00 local warehouse time

- Given an authenticated caller with `orders:write` and `orders:rush` (such as `ops-console`), a valid client ID (such as `c-alder`), sufficient stock in `dallas` or `reno`, available capacity under the operations-approved rule, and a submission time before 14:00 local time at the fulfilling warehouse
- When the caller sends `POST /orders` with the order marked as rush
- Then the server returns HTTP 201 with the created order marked as rush, reserves stock from the fulfilling warehouse, schedules the order ahead of normal orders for same-day shipping, and enforces all rules server-side
- Covers: C-1, C-2, C-4, C-5, C-7

### AC-2: Rush status is visible on GET /orders/{order_id}

- Given an order has been created via `POST /orders` (either rush or normal)
- When a caller requests `GET /orders/{order_id}`
- Then the server returns HTTP 200 with the order payload including its rush status
- Covers: C-3

### AC-3: Caller without orders:rush permission is rejected when marking an order as rush

- Given an authenticated caller that has `orders:write` but not `orders:rush` (such as `client-portal`)
- When the caller sends `POST /orders` with the order marked as rush
- Then the server returns HTTP 403, does not create the order, and does not decrement warehouse stock
- Covers: C-4, C-5, C-7

### AC-4: Unauthenticated caller cannot create a rush or normal order

- Given a request with no `X-Caller` header or an unknown `X-Caller` value
- When the caller sends `POST /orders`
- Then the server returns HTTP 401 and does not mutate store state
- Covers: C-4, C-7

### AC-5: Order logs record client IDs only

- Given a rush or normal order is created via `POST /orders` for client `c-alder`
- When the server emits log entries for the order
- Then the log output contains the client ID (`c-alder`) and contains no client name (`Alder Outdoor`) and no delivery address
- Covers: C-6

### AC-6: Normal orders and existing endpoints remain backward-compatible

- Given an authenticated caller with `orders:write` (such as `client-portal`) and sufficient stock in `dallas` or `reno`
- When the caller omits the rush flag (or marks the order as non-rush) on `POST /orders`, or calls `GET /healthz`, `GET /stock`, or `GET /orders/{order_id}`
- Then existing behavior, status codes, stock reservation order (`dallas` then `reno`), and `quantity` validation (`> 0` and `<= 1000`) continue to work as today
- Covers: C-9

### AC-7: Rush orders are capped at 20% of the day's total capacity

- Given rush orders already scheduled for today use 20% of the day's total shipping capacity across both warehouses (D-1)
- When an authorized caller submits an additional rush order via `POST /orders`
- Then the server does not schedule it as a rush order for today, and normal orders are not displaced
- Covers: C-1, C-8, C-10, C-11, D-1

## API contract

Existing service endpoints (`app/main.py`, `app/store.py`) and how this feature changes them [inputs/current-system.md]:

- `POST /orders` (**changed**) [inputs/current-system.md] [inputs/ticket.md] [inputs/security-policy.md]:
  - **Request (`OrderIn`)**: Keeps existing fields `client_id: str`, `sku: str`, `quantity: int` (`gt=0, le=1000`). Adds an optional rush indicator field (defaults to normal / non-rush when omitted; exact field name and type to be confirmed in Q-8).
  - **Authorization**: Keeps `X-Caller` authentication (`401`) and `orders:write` check (`403`). Adds server-side `orders:rush` permission check (`403`) whenever the request marks the order as rush.
  - **Response (`201`, `OrderOut`)**: Keeps `id`, `client_id`, `sku`, `quantity`, `warehouse`, `status`, `ship_date`. Adds the rush status field.
  - **Errors**: Keeps `401` (missing/unknown caller), `403` (missing `orders:write`, or missing `orders:rush` for a rush order), `422` (unknown `client_id` or invalid input), `409` (insufficient stock in any warehouse). Error code for rush capacity limit or cut-off rejection (if rejection is chosen) to be confirmed in Q-3, Q-5, and Q-8.
- `GET /orders/{order_id}` (**changed**) [inputs/current-system.md] [inputs/ticket.md]:
  - **Response (`200`, `OrderOut`)**: Keeps `id`, `client_id`, `sku`, `quantity`, `warehouse`, `status`, `ship_date`. Adds the rush status field.
  - **Errors**: Keeps `404` (`Order '<order_id>' not found.`).
- `GET /healthz` (**unchanged**) [inputs/current-system.md]: Returns `200` `{"status": "ok"}`.
- `GET /stock` (**unchanged**) [inputs/current-system.md]: Optional `warehouse` query parameter; returns `200` stock map or `404` for an unknown warehouse.

## Open questions

- Q-1: Settled by D-1 (20% of each day's total capacity across both warehouses) [D-1]. Was: What limit (if any) caps rush orders so that other clients' orders (including Kestrel Bikes' 98% within 2 business days contract SLA) are not displaced on normal (~85% capacity) and peak (>95% capacity) days, given Alder expects up to 400 rush orders on peak days? [inputs/ticket.md] [inputs/ops-capacity.md] [inputs/support-notes.md]
- Q-2: Settled by D-1 (per day, across both warehouses) [D-1]. Was: Should the rush capacity limit be enforced per shift, per warehouse per day, or per day across both warehouses (Dallas: 2 shifts x 600 = 1,200/day; Reno: 1 shift x 800 = 800/day; total 2,000/day)? [inputs/ops-capacity.md] [inputs/ticket.md]
- Q-3: Decision needed: What should the service do when a rush order is submitted after the rush capacity limit is reached (reject with an error, schedule as rush for the next shipping day, or downgrade to normal)? [inputs/ticket.md] [inputs/ops-capacity.md] [inputs/support-notes.md]
- Q-4: Decision needed: How does the 14:00 local warehouse time same-day cut-off interact with Reno's single shift (which has no second shift, so orders missing it wait until tomorrow) and Dallas's two shifts, and what are the exact shift cut-off times and warehouse timezones? [inputs/ticket.md] [inputs/ops-capacity.md] [inputs/current-system.md]
- Q-5: Decision needed: What should happen to a rush order submitted at or after 14:00 local warehouse time (reject, schedule as rush for the next day, or treat as a normal order)? [inputs/ticket.md] [inputs/current-system.md]
- Q-6: Decision needed: Who is allowed to place rush orders — is rush restricted to Alder Outdoor or open to all clients, and will `client-portal` be granted `orders:rush` or must rush orders be placed via `ops-console`? [inputs/ticket.md] [inputs/security-policy.md] [inputs/current-system.md]
- Q-7: Decision needed: Has the operations lead signed off on the priority and capacity rules in `decisions.md` as required by the security policy (currently `decisions.md` has no pinned decisions)? [inputs/security-policy.md]
- Q-8: What exact API field name and type should represent rush status on `POST /orders` and `GET /orders/{order_id}` (for example, boolean `rush` vs. string `priority`), and what HTTP status code should be returned if a rush order is rejected for capacity or cut-off reasons? [inputs/ticket.md] [inputs/current-system.md]

## Sources

- inputs/ticket.md: used
- inputs/current-system.md: used
- inputs/ops-capacity.md: used
- inputs/support-notes.md: used
- inputs/security-policy.md: used
