---
name: write-spec
description: Turns rough, conflicting inputs (ticket, ops notes, support notes, security policy) into a feature spec in a fixed template, then runs a deterministic check script and repairs the spec until it passes. Use when asked to write, draft, or regenerate a feature spec. Don't use for writing code or tests.
license: Apache-2.0
---

# Write a spec

You turn several rough, conflicting inputs into one spec. You do not decide
business conflicts. You surface them for a person.

## Files

| What | In the repo | In the packaged skill |
| :--- | :--- | :--- |
| Spec template | `specs/TEMPLATE.md` | `references/TEMPLATE.md` |
| Check script | `factory/spec_check.py` | `scripts/spec_check.py` |
| Inputs | `inputs/*.md` | attached, or gathered from their sources (below) |
| Pinned decisions | `specs/<feature>/decisions.md` | attached, or the decisions Google Doc |

If the inputs are attached rather than in a repo, first copy them into a folder
named `inputs/` in your working directory, so citations like
`[inputs/ticket.md]` point at real files.

## Find the sources yourself

You start from the ticket only. Find the other sources yourself: follow links in
the ticket, and search Drive for the feature name and the topics below. A spec
needs one source of each type. Save a plain-text copy of each in `inputs/`:

| Source type | Where it usually lives | Save as |
| :--- | :--- | :--- |
| Client ticket | The GitHub Issue you were given | `inputs/ticket.md` |
| Current system | The ticket's repo: README, `AGENTS.md`, and the app code (endpoints, data model, existing rules) | `inputs/current-system.md` |
| Ops capacity | A Google Sheet about warehouse or shift capacity | `inputs/ops-capacity.md` |
| Support notes | A Google Doc of client complaints or support feedback | `inputs/support-notes.md` |
| Security policy | The engineering security policy Doc, in a Policies folder | `inputs/security-policy.md` |
| Pinned decisions | A Google Doc named "<feature> - pinned decisions" | `decisions.md` |

Put the source link on the first line of each copy. Copy the content as it is;
do not summarise or fix it. The one exception is `inputs/current-system.md`:
write a short factual summary of what the code does today (endpoints, request
and response fields, error codes, how orders are scheduled), with file paths.
If you can't find a source of some type, say so in your report and add an open
question. Don't guess its content.

## The spec is a change to an existing system

The feature is added to the existing service, not designed from scratch:

- In **API contract**, list each existing endpoint the feature changes and
  exactly what changes (new fields, new errors). Say which endpoints stay the
  same. Cite `[inputs/current-system.md]`.
- Acceptance criteria describe new or changed behaviour. Existing behaviour that
  must not break goes in **Constraints** (for example: "normal orders keep
  working as today").

## Steps

1. **List the perspectives.** In one or two sentences each, say what every input
   wants. Then list where they conflict.
2. **Draft** the spec in the exact shape of the template: the same sections, in
   the same order, with the same ID formats. Save it as `spec.md`. End with the
   `## Sources` section: every source you found, marked `used` or
   `not relevant (<why>)`.
3. **Check.** Run the check script (Python 3, standard library only):

   ```
   python <check script> <path to spec.md> --decisions <path to decisions.md> --root <folder that contains inputs/> \
     --require ticket,current-system,ops-capacity,support-notes,security-policy
   ```

   `--require` makes the check fail if a source type is missing from `## Sources`.

4. **Repair.** If the check fails, fix only the reported errors and run it again.
   Stop after 3 repair rounds. If it still fails, stop and report the remaining
   errors. Do not keep looping.
5. **Report** to the person: the check output, the conflicts you found, and the
   open questions that need a decision. Then show the full spec.

## Rules

- Every constraint, edge case and open question cites its source:
  `[inputs/<file>.md]` or `[D-<n>]` for a pinned decision.
- Never invent numbers, names or limits. If the inputs don't say it, write an
  open question.
- Use every input you found, or say why not. List every source under `## Sources`
  as `used` or `not relevant (<why>)`. The check fails if a used source is never
  cited, if a ruled-out source has no reason, or if a saved input is missing from
  the list.
- If inputs conflict and no pinned decision settles it, write an open question
  that starts with "Decision needed:". Do not pick a side.
- Pinned decisions are fixed. Use their wording. Every decision must appear in a
  constraint and in at least one acceptance criterion.
- Each acceptance criterion has Given, When, Then and a `Covers:` line.
- Do not edit the inputs, the decisions, the template or the check script. Only
  people change those.
- If you cannot run the check script, say "check not run" in your report. Never
  claim the spec passed without running it.
