# Act 1 in Gemini Agent: first test run

Goal of this run: find out what Gemini Agent can really do with our skill,
before we design the stage moments around it.

## 1. Build the two files (local)

```
python factory/package_skill.py
```

This writes:

- `dist/write-spec.zip`: the skill (`SKILL.md`, `scripts/spec_check.py`, `references/TEMPLATE.md`)
- `dist/rush-orders-inputs.zip`: the four inputs plus `decisions.md`

## 2. Turn on skills (admin, once)

In the Gemini Enterprise admin settings for the demo org, turn on the skills
feature. Optionally also turn on skill sharing **with admin review**. That is
the "vetted skills" story: people can propose skills, and an admin approves
them before others can use them.

## 3. Upload the skill

Gemini Enterprise web app → **Skills** → add → **Upload skill** → choose
`dist/write-spec.zip`. Check that the file tree shows `scripts/` and
`references/`.

## 4. Run it

Upload the files in `demo/act1-data/` to Drive first (see its README). The
ticket is GitHub Issue #1. Then start a new chat with Gemini Agent and send:

> Use the write-spec skill for the rush orders feature. The inputs are the
> client ticket (GitHub issue MKand/softwareFactorywithGA#1), the "Ops capacity
> (week 14)" sheet, the "Support notes - delivery complaints" doc, the
> "Engineering security policy" doc, and the decisions doc "Rush orders - pinned
> decisions". Write the spec, run the skill's check script and repair until it
> passes (at most 3 rounds). Then report the check output, the conflicts between
> the inputs, and the open questions that need a decision.

If Gemini Agent can't reach GitHub, attach `dist/rush-orders-inputs.zip`
instead.

Then the ops lead adds the decision to the decisions doc:

> D-1: Rush orders may use at most 20% of each day's total shipping capacity
> across both warehouses. (Operations lead, 2026-12-09)

and you send:

> The decisions doc changed. Regenerate the spec and run the check again.

## 5. Record what happened

| Question | Result |
| :--- | :--- |
| Did it pick up the skill (by name or automatically)? | |
| Did it read all four sources (GitHub issue, Sheet, two Docs)? | |
| Did it save copies under `inputs/` with the expected names? | |
| Did it **run** `scripts/spec_check.py`, or only claim to? (Look for the real `PASS`/`FAIL` output.) | |
| How many repair rounds did it need? | |
| Did it raise the conflict (client priority vs. other clients vs. capacity) as "Decision needed"? | |
| Did it raise the per-day vs. per-shift ambiguity? | |
| After D-1, did the cap show up in Constraints and an acceptance criterion? | |
| Can it save the spec as a file or Google Doc we can download? | |
| Time from prompt to final answer | |

Bring the results (or the chat link) back and we tune the skill, the inputs and
the prompt from there.

## Fallback

If the skill can't run scripts in Gemini Agent, open the repo in Antigravity and
use `factory/prompts/define-spec.md`. It uses the same skill and check.
