# AGENTS.md

How agents work in this repo. Keep changes small and follow these rules.

## What this repo is

A neutral demo of an agentic software factory, built on a fictional warehouse
service. No real customer names, code or data, ever.

## Rules

- Specs come first. Code must trace back to an acceptance criterion in
  `specs/<feature>/spec.md`.
- Use the skills in `.agents/skills/`. To write a spec, use `write-spec`.
- Fixed checks decide, agents repair. Never edit a check to make it pass:
  `factory/`, `.github/`, `specs/TEMPLATE.md`, `inputs/` and any
  `decisions.md` are changed by people only.
- Never invent facts. Cite inputs, or write an open question.
- Stop after 3 repair attempts and report what is still failing.
- Never write credentials or secrets into the repo.
- Leave changes uncommitted unless a person asks you to commit.

## Commands

```
python factory/spec_check.py specs/rush-orders/spec.md   # check a spec
uv run pytest -q                                         # run tests
```
