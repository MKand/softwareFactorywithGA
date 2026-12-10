# Software Factory Demo

A neutral demo of an agentic software factory, using a fictional warehouse service
(Dallas and Reno). One business rule ("rush orders ship first, capped at 20% of
daily capacity") goes from rough inputs to a spec, to code, to a vetted and gated
release.

- **Act 1, Decide once:** an agent turns conflicting inputs into a spec that
  passes a fixed check. A person pins the key decision.
- **Act 2, Build (not shown in the demo):** a local Antigravity session builds
  the feature from the spec's acceptance criteria and opens a PR.
- **Act 3, Prove it was honoured:** a Scion agent team on GKE checks the PR
  against the spec, and fixed rules decide when a person needs to look.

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
factory/pr_gate.py         Deterministic PR gate for Act 3, no LLM
scion/templates/           Act 3 Scion agents: orchestrator, spec-tracer, tester, security
.github/workflows/         factory-vet: the PR label that starts the Scion team
factory/prompts/           Prompt used to run Act 1
docs/gemini-agent.md       How to run Act 1 in Gemini Agent
docs/scion-act3.md         How Act 3 runs on hosted Scion, and its one-time setup
tests/                     Tests for the spec check
```

## Requirements

**Local**

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- For the Act 1 fallback: Antigravity (reads `AGENTS.md` and `.agents/skills/` natively)

**Cloud**

- A Gemini Enterprise org with Gemini Agent enabled (Act 1, main path)
- Act 3: a hosted Scion hub (Cloud Run + IAP) with agents on GKE Autopilot, and
  this repo on GitHub. See [docs/scion-act3.md](docs/scion-act3.md)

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

## Act 3: vet the PR

Add the `factory:vet` label to the PR. See [docs/scion-act3.md](docs/scion-act3.md).
To run the gate by hand on collected evidence:

```
python factory/pr_gate.py evidence/ --spec specs/rush-orders/spec.md
```
