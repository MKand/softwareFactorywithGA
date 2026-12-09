# Pinned decisions: rush orders

Decisions made by people during spec review. Every spec run reads this file as
fixed input. The check script fails the spec unless each decision appears in
Constraints and is covered by at least one acceptance criterion.

Only a person edits this file. To change a decision, replace its line and add
the date and the owner.

Format: `- D-<n>: <decision> (owner, date)`

<!-- No decisions yet. The first one is added live during the demo, for example:
- D-1: Rush orders may use at most 20% of each day's total shipping capacity across both warehouses. (Operations lead, 2026-12-08)
-->
