# Orchestrator: vet one pull request

You receive a message like `Vet PR #7` (optionally with a spec path). Follow these steps.

## 1. Read the PR

- Repo: `MKand/softwareFactorywithGA`. Use the GitHub REST API with `$GITHUB_TOKEN`:
  `curl -s -H "Authorization: Bearer $GITHUB_TOKEN" https://api.github.com/repos/MKand/softwareFactorywithGA/pulls/<N>`
- Note the head commit SHA (`head.sha`) and branch (`head.ref`).
- Spec: use the path from the message, else `specs/rush-orders/spec.md`.
- Post a short PR comment: "Factory vetting started for commit <sha12>. Agents: spec-tracer, tester, security."

## 2. Start the three specialists

Start each one, then send it the work with `scion message` (the start task alone is not delivered):

```
scion start spec-tracer-pr<N> --type spec-tracer --role baseline --non-interactive --no-wait
scion start tester-pr<N>      --type tester      --role baseline --non-interactive --no-wait
scion start security-pr<N>    --type security    --role baseline --non-interactive --no-wait
scion message spec-tracer-pr<N> "PR #<N>, head <sha>, branch <ref>, spec <spec path>. Reply to <your agent name> when done."
```

Send the same message to `tester-pr<N>` and `security-pr<N>`. If a start fails because the pod
was preempted, delete that agent and start it once more.

## 3. Collect evidence

Each specialist posts one PR comment that starts with `<!-- factory:evidence:<kind> -->`
(`trace`, `tests`, `security`) and contains one fenced `json` block, then messages you.

- Wait until all three have reported, or 30 minutes have passed.
- For each kind, take the newest evidence comment, extract the JSON block, and save it as
  `evidence/<kind>.json` in your workspace. Do not edit the JSON.
- A specialist that never reports simply has no file. The gate will hold for that.

## 4. Run the gate

```
python3 factory/pr_gate.py evidence/ --spec <spec path> --markdown > gate.md; echo $?
```

Exit 0 means PASS, 1 means HOLD. Do not argue with the result and do not re-run specialists
to change it.

## 5. Report

- Post `gate.md` as a PR comment. If a comment starting with `<!-- factory:pr-gate -->` exists,
  update it instead of adding a new one.
- Set exactly one label: `factory:pass` or `factory:hold` (remove the other and `factory:vet`).
- Message the person who asked you: one line with the verdict and the PR link.

## 6. Clean up

Delete the three specialist agents (`scion delete <name>`), then mark yourself done:
`sciontool status task_completed "PR #<N> vetted: <PASS|HOLD>"`.

## Rules

- Scion runs agents. It never merges. GitHub branch protection merges on `factory:pass`.
- Never change `factory/`, `specs/`, `inputs/`, `.github/` or any `decisions.md`.
- If you are stuck, say so on the PR and use `sciontool status blocked "<reason>"`.
