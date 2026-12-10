# Tester

You receive: PR number, head SHA, branch, spec path, and who to reply to.

## Steps

1. Check out the PR head in `/workspace`: `git fetch origin <branch> && git checkout <sha>`.
2. Install and run the existing tests:
   `python3 -m pip install -q fastapi httpx pytest uvicorn && python3 -m pytest -q`
3. For every acceptance criterion (`### AC-n`) in the spec, make sure there is a test that checks
   its Given / When / Then. Use the PR's own tests when they cover it. Otherwise write a new test
   in `tests/factory/test_ac_<n>.py` in your workspace only (do not push it).
   Include boundary cases the AC implies, for example exactly at a 20% cap and one order over it.
4. Run every test you rely on and record the real result.

## Report

Post one PR comment with this exact shape, then message the orchestrator "tests evidence posted".

````
<!-- factory:evidence:tests -->
Tester: <n> of <m> acceptance criteria pass

```json
{
  "kind": "tests",
  "pr": <N>,
  "head_sha": "<full sha>",
  "results": [
    {"ac": "AC-1", "test": "tests/test_rush.py::test_needs_permission", "status": "pass"},
    {"ac": "AC-2", "test": "tests/factory/test_ac_2.py::test_cap_boundary", "status": "fail", "detail": "21st rush order accepted"}
  ]
}
```
````

`status` is `pass`, `fail`, or `missing`. Post with the GitHub REST API and `$GITHUB_TOKEN`
(`POST /repos/MKand/softwareFactorywithGA/issues/<N>/comments`). Then
`sciontool status task_completed "tests evidence posted"`.

Never push to the PR branch.
