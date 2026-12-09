# The write-spec skill in Agent Registry

Agent Registry is the governed catalog for agents, MCP servers and skills in
the Google Cloud project. Gemini Agent stores and reads skills through it. For
the demo, it is where "vetted skills" becomes visible: one place, with a
security scan, a pinned revision and access control.

## Current state (Argolis project `agentic-platform-demo`, ID `agentic-platform-demo-495009`)

| Field | Value |
| :--- | :--- |
| Resource | `projects/agentic-platform-demo-495009/locations/global/skills/private-write-spec` |
| Display name | `write-spec` |
| Scanning policy | `ENABLED_BLOCKING` (a revision with findings can't be downloaded) |
| Scan findings | none |
| State | `ACTIVE`, one pinned default revision |

Agent Registry adds a `private-` prefix to the skill ID when no publisher is set.

## Publish (or re-publish)

```
python factory/package_skill.py
gcloud agent-registry skills create write-spec \
  --project agentic-platform-demo-495009 --location global \
  --display-name write-spec \
  --description "Turns rough, conflicting inputs into a feature spec in a fixed template, then runs a deterministic check script and repairs the spec until it passes. Use when asked to write, draft, or regenerate a feature spec." \
  --type simple --scanning-policy enabled-blocking --target-state active \
  --payload dist/write-spec.zip
```

Check it:

```
gcloud agent-registry skills describe private-write-spec --project agentic-platform-demo-495009 --location global
gcloud agent-registry findings list --project agentic-platform-demo-495009 --location global
```

## Publish a new revision

`skills update` can't take a new ZIP. Create a revision (its ID must look like
`rev-<uuid>`), then point the default at it:

```
python factory/package_skill.py
R=rev-$(python3 -c "import uuid; print(uuid.uuid4())")
gcloud alpha agent-registry skills revisions create $R --skill private-write-spec \
  --location global --project agentic-platform-demo-495009 --payload dist/write-spec.zip
gcloud agent-registry skills update private-write-spec --location global --project agentic-platform-demo-495009 \
  --default-revision projects/agentic-platform-demo-495009/locations/global/skills/private-write-spec/revisions/$R
```

Pinned revisions are a good stage point: the agent uses exactly the version
that was scanned and approved. With `enabled-blocking` scanning, setting a new
default revision fails with `FAILED_PRECONDITION ... pending scan results` until
the scan finishes (about a minute). That error is itself a good governance moment.

## What to show on stage

1. Cloud console → Agent Registry → Skills: `write-spec` next to the
   Google-published skills, with scanning on and a pinned revision.
2. Gemini Agent uses that skill to write the spec.

## Still to verify

- Does Gemini Agent list `private-write-spec` under Skills on its own, or does
  it only see skills uploaded through the Gemini Enterprise UI?
- If we upload `dist/write-spec.zip` in the Gemini Enterprise UI instead, does a
  new entry appear in `gcloud agent-registry skills list`? If yes, the UI upload
  is the cleaner demo path, and Agent Registry is where we show the governance.
