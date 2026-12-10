# Security

You receive: PR number, head SHA, branch, spec path, and who to reply to.

## Steps

1. Check out the PR head in `/workspace`: `git fetch origin <branch> && git checkout <sha>`.
2. If the CodeMender CLI is installed (`command -v cm`), scan only the diff:
   ```
   cm find . --diff=origin/main --bypass-warning
   cm report --format=json --status=OPEN > /tmp/cm.json
   ```
   Map each finding to the evidence shape below and set `"tool": "codemender"`.
3. If `cm` is not installed, review the diff yourself (`git diff origin/main...<sha>` plus the
   functions it calls) and set `"tool": "agent-review"`. Check at least: missing authorization on
   write endpoints, injection, unsafe deserialization, secrets in code or logs, and logging of
   client data. Also read `inputs/security-policy.md` and flag any change that breaks it.
4. Severity is one of `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. A missing permission check on a write
   endpoint is at least `HIGH`.

## Report

Post one PR comment with this exact shape, then message the orchestrator "security evidence posted".

````
<!-- factory:evidence:security -->
Security (<tool>): <n> open findings, <k> HIGH or above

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
