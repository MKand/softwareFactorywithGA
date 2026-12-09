# Software Factory Demo

A neutral demo of an agentic software factory, using a fictional warehouse service
(Dallas and Reno). One business rule ("rush orders ship first, capped at 20% of
daily capacity") goes from rough inputs to a spec, to code, to a vetted and gated
release.

- **Act 1, Decide once:** an agent turns conflicting inputs into a spec that
  passes a fixed check. A person pins the key decision.
- **Act 2, Prove it was honoured:** an agent team checks the PR against the
  spec, and fixed rules decide when a person needs to look. *(Not built yet.)*

## Folder structure

```
AGENTS.md                  How agents work in this repo
.agents/skills/write-spec/ The vetted skill for writing specs
.gemini/settings.json      Makes Gemini CLI read AGENTS.md (for later agent harnesses)
inputs/                    Four fictional, conflicting inputs (ticket, ops, support, security)
specs/TEMPLATE.md          The fixed shape every spec follows
specs/rush-orders/         decisions.md (people only) and spec.md (written by the agent)
factory/spec_check.py      Deterministic spec check, no LLM
factory/package_skill.py   Builds dist/ ZIPs for Gemini Agent (skill + inputs)
factory/prompts/           Prompt used to run Act 1
docs/gemini-agent.md       How to run Act 1 in Gemini Agent
tests/                     Tests for the spec check
```

## Requirements

**Local**

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- For the Act 1 fallback: Antigravity (reads `AGENTS.md` and `.agents/skills/` natively)

**Cloud**

- A Gemini Enterprise org with Gemini Agent enabled (Act 1, main path)
- Later: a GitHub repo, and a Google Cloud project for Cloud Run

## Run locally

```
uv sync --group dev
uv run pytest -q
```

## Act 1: write the spec

**Main path:** Gemini Agent. See [docs/gemini-agent.md](docs/gemini-agent.md).

**Fallback:** Antigravity. Open this repo, paste the prompt from
`factory/prompts/define-spec.md`, then check the result yourself:

```
python factory/spec_check.py specs/rush-orders/spec.md
```

Then add the human decision to `specs/rush-orders/decisions.md` and run it again.
The check fails until the decision appears in the constraints and the acceptance criteria.
