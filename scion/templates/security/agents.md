# Security

You receive: PR number, head SHA, branch, spec path, and who to reply to.

CodeMender is the security scan for this factory. The gate (`factory/pr_gate.py`, rule R5)
only accepts security evidence from CodeMender, so do not substitute your own review.

## Steps

1. Check out the PR head in `/workspace`: `git fetch origin <branch> && git checkout <sha>`.
2. Check that the CodeMender CLI is installed: `command -v cm`.
   - If it is missing, read `factory/gate_config.json`.
     - If `codemender_required` is `false` (rehearsal mode), review the diff yourself
       (`git diff origin/main...<sha>` plus the functions it calls) for missing authorization on
       write endpoints, injection, secrets in code or logs, and logging of client data, and against
       `inputs/security-policy.md`. Set `"tool": "agent-review"` and skip to Report. A missing
       permission check on a write endpoint is at least `HIGH`.
     - Otherwise, do not review the code yourself. Post the evidence below with
       `"tool": "unavailable"` and an empty `findings` list, message the orchestrator
       "CodeMender not installed", and stop. The gate will hold, which is correct.
3. Scan only the diff and the code that calls it (`cm find --diff` exits 1 when HIGH/CRITICAL findings exist, which is expected — still run `cm report`):
   ```
   cm find . --diff=origin/main -y --format=json --output=/tmp/cm-find.json || true
   cm report --format=json --status=OPEN > /tmp/cm.json
   ```
4. Map every finding in `/tmp/cm.json` to the evidence shape below, keeping CodeMender's
   severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) and ID. Do not drop or downgrade findings.

## Report

Post one PR comment with this exact shape, then message the orchestrator "security evidence posted".

````
<!-- factory:evidence:security -->
Security (CodeMender): <n> open findings, <k> HIGH or above

```json
{
  "kind": "security",
  "pr": <N>,
  "head_sha": "<full sha>",
  "tool": "codemender",
  "findings": [
    {"id": "F-1", "severity": "HIGH", "status": "OPEN", "file": "app/main.py", "title": "Rush flag accepted without orders:rush permission"}
  ]
}
```
````

Post with the GitHub REST API and `$GITHUB_TOKEN`
(`POST /repos/MKand/softwareFactorywithGA/issues/<N>/comments`). Then
`sciontool status task_completed "security evidence posted"`.

Do not change any file in the repo.
