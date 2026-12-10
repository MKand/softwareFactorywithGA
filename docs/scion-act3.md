# Act 3: Scion verifies the PR

A person clicks one button on the PR (the `factory:vet` label). A Scion orchestrator
on GKE starts three agents that each post evidence on the PR. A fixed script
(`factory/pr_gate.py`, no LLM) turns that evidence into PASS or HOLD. GitHub merges
on `factory:pass`. Scion never merges.

## How it fits together

| Piece | Where | Job |
| :--- | :--- | :--- |
| `.github/workflows/factory-vet.yml` | GitHub Actions | On the `factory:vet` label, signs in to GCP with Workload Identity Federation, gets through IAP, starts `orchestrator-pr<N>` |
| `scion/templates/orchestrator` | Scion hub | Starts the three agents, collects their evidence, runs the gate, posts the result and label |
| `scion/templates/spec-tracer` | Scion hub | Maps every changed hunk to an `AC-n`; flags changes to pinned decisions (`D-n`) |
| `scion/templates/tester` | Scion hub | One passing test per acceptance criterion, run against the PR head |
| `scion/templates/security` | Scion hub | CodeMender on the diff (required: gate rule R5 holds without it) |
| `factory/pr_gate.py` | Repo | Rules R1 to R5 (see the docstring). Exit 0 PASS, 1 HOLD |

Evidence format: each agent posts one PR comment starting with
`<!-- factory:evidence:<trace|tests|security> -->` and one fenced `json` block. The
shapes are in each template's `agents.md` and in `tests/test_pr_gate.py`.

## Hosted Scion (already deployed)

- Hub: https://sf-h1-2ip4i2c2fq-ez.a.run.app (Cloud Run behind IAP, `europe-west4`)
- Agents: GKE Autopilot cluster `sf-agents`, namespace `sf-h1`, identity `sf-h1-agent` (Vertex AI)
- Hub project: `software-factory` (`3dae6124-ee97-4de0-8f15-f7a182dca889`), clone-per-agent
- Project env: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_REGION`, `AGY_ADC_AUTH=true`; secret `GITHUB_TOKEN`

## One-time setup

1. Upload the templates to the hub project (from a shell with the Scion CLI pointed at the hub):

   ```
   for t in orchestrator spec-tracer tester security; do
     scion --project 3dae6124-ee97-4de0-8f15-f7a182dca889 templates push scion/templates/$t --scope project
   done
   ```

2. Let this repo's GitHub Actions act as `scion-cli-sf-h1` without keys (a person runs these):

   ```
   P=agentic-platform-demo-495009; N=930918848655; REPO=MKand/softwareFactorywithGA
   SA=scion-cli-sf-h1@$P.iam.gserviceaccount.com
   gcloud iam workload-identity-pools create github --project=$P --location=global
   gcloud iam workload-identity-pools providers create-oidc softwarefactory --project=$P \
     --location=global --workload-identity-pool=github \
     --issuer-uri=https://token.actions.githubusercontent.com \
     --attribute-mapping=google.subject=assertion.sub,attribute.repository=assertion.repository \
     --attribute-condition="assertion.repository=='$REPO'"
   MEMBER=principalSet://iam.googleapis.com/projects/$N/locations/global/workloadIdentityPools/github/attribute.repository/$REPO
   gcloud iam service-accounts add-iam-policy-binding $SA --project=$P --role=roles/iam.workloadIdentityUser --member=$MEMBER
   gcloud iam service-accounts add-iam-policy-binding $SA --project=$P --role=roles/iam.serviceAccountOpenIdTokenCreator --member=$MEMBER
   ```

3. Add the hub access token as a repo secret: `gh secret set SCION_HUB_TOKEN --repo MKand/softwareFactorywithGA`.
4. Create the labels: `factory:vet`, `factory:pass`, `factory:hold`.
5. Branch protection on `main`: require the `factory:pass` label (or a status check that reads it) before merge.

## Running it

- Open the PR (built locally by Antigravity), then add the `factory:vet` label.
- Or: Actions tab, `factory-vet`, Run workflow, enter the PR number.
- Watch the PR: three evidence comments appear, then the gate comment and a `factory:pass` or `factory:hold` label.

## Known quirks

- The first agent on a cold Autopilot node can be preempted by GKE system pods. The orchestrator retries once.
- The task given at `scion start` is not delivered; work is always handed over with `scion message`.
- CodeMender is required (rule R5). It needs an allowlisted project and the `cm` client in the agent image; until both are in place every run holds on R5.
