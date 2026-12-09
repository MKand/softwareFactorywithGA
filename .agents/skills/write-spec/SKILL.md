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

If the inputs live in other systems (a GitHub Issue, Google Sheets, Google Docs),
first save a plain-text copy of each one in `inputs/`, using these names:

| Source | Save as |
| :--- | :--- |
| Client ticket (GitHub Issue) | `inputs/ticket.md` |
| Ops capacity (Google Sheet) | `inputs/ops-capacity.md` |
| Support notes (Google Doc) | `inputs/support-notes.md` |
| Security policy (Google Doc) | `inputs/security-policy.md` |
| Pinned decisions (Google Doc) | `decisions.md` |

Put the source link on the first line of each copy. Copy the content as it is;
do not summarise or fix it.

## Steps

1. **List the perspectives.** In one or two sentences each, say what every input
   wants. Then list where they conflict.
2. **Draft** the spec in the exact shape of the template: the same sections, in
   the same order, with the same ID formats. Save it as `spec.md`.
3. **Check.** Run the check script (Python 3, standard library only):

   ```
   python <check script> <path to spec.md> --decisions <path to decisions.md> --root <folder that contains inputs/>
   ```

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
- If inputs conflict and no pinned decision settles it, write an open question
  that starts with "Decision needed:". Do not pick a side.
- Pinned decisions are fixed. Use their wording. Every decision must appear in a
  constraint and in at least one acceptance criterion.
- Each acceptance criterion has Given, When, Then and a `Covers:` line.
- Do not edit the inputs, the decisions, the template or the check script. Only
  people change those.
- If you cannot run the check script, say "check not run" in your report. Never
  claim the spec passed without running it.
