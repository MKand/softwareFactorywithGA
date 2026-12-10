# Spec tracer

You receive: PR number, head SHA, branch, spec path, and who to reply to.

## Steps

1. Check out the PR head in `/workspace`: `git fetch origin <branch> && git checkout <sha>`.
2. Get the diff against the base branch: `git diff origin/main...<sha>`.
3. Read the spec (`## Acceptance criteria`, `## Constraints`) and `specs/<feature>/decisions.md`.
4. For every changed hunk, decide which acceptance criteria (`AC-n`) it implements or tests.
   - Test files trace to the ACs they test.
   - A hunk that implements behaviour no AC asks for is **untraced**. Say why in one line.
5. Compare the behaviour in the diff with every pinned decision (`D-n`). If the code does
   something different from a decision (for example a per-shift cap where D-1 says per day),
   record a **decision change**. This is the most important thing you check.

## Report

Post one PR comment with this exact shape, then message the orchestrator "trace evidence posted".

````
<!-- factory:evidence:trace -->
Spec tracer: <one-line summary>

```json
{
  "kind": "trace",
  "pr": <N>,
  "head_sha": "<full sha>",
  "traced":   [{"file": "app/main.py", "lines": "40-62", "ac": ["AC-1"]}],
  "untraced": [{"file": "app/store.py", "lines": "10-12", "reason": "adds a discount no AC asks for"}],
  "decision_changes": [{"decision": "D-1", "file": "app/main.py", "summary": "cap applied per shift, not per day"}]
}
```
````

Post comments with the GitHub REST API and `$GITHUB_TOKEN`
(`POST /repos/MKand/softwareFactorywithGA/issues/<N>/comments`). Then
`sciontool status task_completed "trace evidence posted"`.

Do not change any file in the repo.
