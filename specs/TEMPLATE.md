# Spec: <feature name>

<!--
Fixed shape. Keep every section, in this order. The check script
(factory/spec_check.py) fails the spec if anything below is missing.

ID and citation rules:
- Constraints:  "- C-<n>: <rule> [inputs/<file>.md]" or "[D-<n>]" for a pinned decision.
- Edge cases:   "- E-<n>: <situation> -> <expected handling> [source]"
- Acceptance:   "### AC-<n>: <title>" followed by Given / When / Then / Covers lines.
                "Covers:" lists the C- and D- IDs this criterion proves.
- Open questions: "- Q-<n>: <question> [source]". Use these instead of guessing.
Every fact must cite where it came from. Never invent numbers.
-->

## Outcome

<What is true for users and the business when this is done. 1-3 sentences.>

## Success metrics

- <How we will know in production, with a number and a source.>

## Constraints

- C-1: <security, performance or business rule> [inputs/<file>.md]

## Edge cases

- E-1: <likely failure or unusual situation> -> <expected handling> [inputs/<file>.md]

## Acceptance criteria

### AC-1: <short title>

- Given <starting state>
- When <action>
- Then <observable result>
- Covers: C-1

## API contract

<Endpoints, request and response fields, and error codes.>

## Open questions

- Q-1: <what the inputs do not answer, or where they conflict> [inputs/<file>.md]

## Sources

<!--
Every source you found, and whether you used it. One line each:
- inputs/<file>.md: used
- inputs/<file>.md: not relevant (<why>)
Put the original link (issue, Doc, Sheet) on the first line of the saved copy.
-->

- inputs/<file>.md: used
