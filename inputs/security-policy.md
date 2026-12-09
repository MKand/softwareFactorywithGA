# Engineering security policy (excerpt)

Applies to all services in the warehouse platform.

1. Every endpoint that changes data (`POST`, `PUT`, `PATCH`, `DELETE`) requires
   an authenticated caller.
2. Only callers with the `orders:rush` permission may mark an order as rush.
3. Logs must not contain client names or delivery addresses. Use client IDs.
4. Every new business rule must be enforced on the server, never only in a
   client application.
5. Changes to priority or capacity rules need sign-off from the operations lead.
