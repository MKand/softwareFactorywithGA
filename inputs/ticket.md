# Ticket WH-142: Rush orders for Alder Outdoor

**Reporter:** Account manager, Alder Outdoor (our largest client)
**Priority:** High

Alder's rush orders keep shipping late during their spring campaign. Last
week 31 of their 120 rush orders missed the same-day cut-off because they sat
in the normal queue behind other clients' orders.

What Alder asks for:

- Orders marked `rush` ship before all normal orders, from whichever warehouse
  has the stock (Dallas or Reno).
- Rush orders placed before 14:00 local warehouse time ship the same day.
- They expect up to 400 rush orders on peak days.
- They want to see the rush status on `GET /orders/{id}`.
