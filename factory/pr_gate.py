"""Deterministic PR gate. No LLM.

Reads the evidence that the Act 3 agents collected for one pull request and
decides PASS or HOLD with fixed rules. Agents gather evidence; this script
decides; people handle every HOLD.

Evidence files (one per agent, all for the same PR head commit):

    trace.json     from spec-tracer   which change maps to which acceptance criterion
    tests.json     from tester        one test result per acceptance criterion
    security.json  from security      open findings from CodeMender (or the fallback scanner)

Rules, in order. Any hit means HOLD:

    R1  every evidence file is present, valid, and for the same PR and head commit
    R2  every changed hunk traces to an acceptance criterion in the spec
    R3  the PR does not change a pinned human decision (D-n); that needs a person
    R4  every acceptance criterion has a test, and every test passes
    R5  the security scan was done by CodeMender, and has no open finding at HIGH or CRITICAL
        (factory/gate_config.json can turn off the CodeMender requirement for rehearsals;
        the gate then says so on every PR)

Usage:
    python factory/pr_gate.py evidence/ --spec specs/rush-orders/spec.md
    python factory/pr_gate.py evidence/ --spec specs/rush-orders/spec.md --json
    python factory/pr_gate.py evidence/ --spec specs/rush-orders/spec.md --markdown

Exit code 0 on PASS, 1 on HOLD.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

EVIDENCE_FILES = {"trace": "trace.json", "tests": "tests.json", "security": "security.json"}
REQUIRED_SECURITY_TOOL = "codemender"
CONFIG_PATH = Path(__file__).with_name("gate_config.json")
BLOCKING_SEVERITIES = {"HIGH", "CRITICAL"}
KNOWN_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
AC_HEADING = re.compile(r"^### (AC-\d+):\s*\S", re.MULTILINE)
DECISION_ID = re.compile(r"^D-\d+$")


@dataclass
class Verdict:
    holds: list[str] = field(default_factory=list)
    needs_person: list[str] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    stats: dict[str, object] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return not self.holds

    def to_dict(self) -> dict[str, object]:
        return {
            "verdict": "PASS" if self.passed else "HOLD",
            "holds": self.holds,
            "needs_person": self.needs_person,
            "notices": self.notices,
            "stats": self.stats,
        }


def spec_acceptance_criteria(spec_text: str) -> list[str]:
    """Return AC IDs in the order the spec defines them."""
    return AC_HEADING.findall(spec_text)


def load_evidence(evidence_dir: Path, verdict: Verdict) -> dict[str, dict]:
    """Load the three evidence files. Missing or broken files are R1 holds."""
    loaded: dict[str, dict] = {}
    for kind, name in EVIDENCE_FILES.items():
        path = evidence_dir / name
        if not path.is_file():
            verdict.holds.append(f"R1: missing {name} (the {kind} agent did not report)")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            verdict.holds.append(f"R1: {name} is not valid JSON ({exc.msg})")
            continue
        if not isinstance(data, dict) or data.get("kind") != kind:
            verdict.holds.append(f'R1: {name} must be an object with "kind": "{kind}"')
            continue
        loaded[kind] = data
    return loaded


def check_same_commit(evidence: dict[str, dict], verdict: Verdict) -> None:
    """R1: all evidence describes the same PR and the same head commit."""
    prs = {kind: data.get("pr") for kind, data in evidence.items()}
    shas = {kind: data.get("head_sha") for kind, data in evidence.items()}
    for kind, sha in shas.items():
        if not isinstance(sha, str) or not sha:
            verdict.holds.append(f"R1: {kind} evidence has no head_sha")
    if len({str(p) for p in prs.values()}) > 1:
        verdict.holds.append(f"R1: evidence is for different PRs {prs}")
    if len({s for s in shas.values() if s}) > 1:
        verdict.holds.append(f"R1: evidence is for different commits {shas}")
    if evidence:
        verdict.stats["pr"] = next(iter(prs.values()))
        verdict.stats["head_sha"] = next(iter(shas.values()))


def check_trace(trace: dict, spec_acs: list[str], verdict: Verdict) -> None:
    """R2 every hunk traces to a real AC; R3 no pinned decision is changed."""
    traced = trace.get("traced") or []
    untraced = trace.get("untraced") or []
    for hunk in traced:
        for ac in hunk.get("ac") or []:
            if ac not in spec_acs:
                verdict.holds.append(
                    f"R2: {hunk.get('file', '?')} cites {ac}, which is not in the spec"
                )
    for hunk in untraced:
        verdict.holds.append(
            f"R2: {hunk.get('file', '?')} {hunk.get('lines', '')} traces to no acceptance "
            f"criterion ({hunk.get('reason', 'no reason given')})".replace("  ", " ")
        )
    for change in trace.get("decision_changes") or []:
        decision = change.get("decision", "?")
        if not DECISION_ID.match(str(decision)):
            verdict.holds.append(f"R3: decision change names an unknown decision {decision!r}")
            continue
        message = (
            f"R3: changes pinned decision {decision} in {change.get('file', '?')}: "
            f"{change.get('summary', 'no summary')}"
        )
        verdict.holds.append(message)
        ask = f"{decision} owner must confirm or reject the change"
        if ask not in verdict.needs_person:
            verdict.needs_person.append(ask)
    verdict.stats["hunks_traced"] = len(traced)
    verdict.stats["hunks_untraced"] = len(untraced)


def check_tests(tests: dict, spec_acs: list[str], verdict: Verdict) -> None:
    """R4: each AC has at least one test and every test passes."""
    results = tests.get("results") or []
    covered: set[str] = set()
    failed = 0
    for result in results:
        ac = result.get("ac")
        status = str(result.get("status", "")).lower()
        if ac not in spec_acs:
            verdict.holds.append(f"R4: test {result.get('test', '?')} cites unknown {ac}")
            continue
        covered.add(ac)
        if status != "pass":
            failed += 1
            verdict.holds.append(f"R4: {ac} test {result.get('test', '?')} is {status or 'missing'}")
    for ac in spec_acs:
        if ac not in covered:
            verdict.holds.append(f"R4: {ac} has no test")
    verdict.stats["acs_total"] = len(spec_acs)
    verdict.stats["acs_tested"] = len(covered)
    verdict.stats["tests_failed"] = failed


def load_config(path: Path = CONFIG_PATH) -> dict:
    """Gate settings owned by people. Missing file means the strict defaults."""
    if not path.is_file():
        return {"codemender_required": True}
    return json.loads(path.read_text(encoding="utf-8"))


def check_security(security: dict, verdict: Verdict, codemender_required: bool = True) -> None:
    """R5: CodeMender ran, and no open finding is at a blocking severity. Unknown severities block too."""
    tool = str(security.get("tool", "")).lower()
    if tool != REQUIRED_SECURITY_TOOL:
        if codemender_required:
            verdict.holds.append(
                f"R5: security evidence comes from {tool or 'an unnamed tool'}, not CodeMender; "
                "the security scan must be CodeMender"
            )
        else:
            verdict.notices.append(
                f"REHEARSAL: security scan by {tool or 'an unnamed tool'}, not CodeMender "
                "(codemender_required is false in factory/gate_config.json)"
            )
    if tool in ("", "unavailable"):
        verdict.holds.append("R5: no security scan was run")
    findings = security.get("findings") or []
    blocking = 0
    for finding in findings:
        if str(finding.get("status", "OPEN")).upper() != "OPEN":
            continue
        severity = str(finding.get("severity", "")).upper()
        if severity in BLOCKING_SEVERITIES or severity not in KNOWN_SEVERITIES:
            blocking += 1
            verdict.holds.append(
                f"R5: open {severity or 'UNRATED'} finding {finding.get('id', '?')} in "
                f"{finding.get('file', '?')}: {finding.get('title', 'no title')}"
            )
    verdict.stats["security_tool"] = security.get("tool", "unknown")
    verdict.stats["security_findings_open"] = sum(
        1 for f in findings if str(f.get("status", "OPEN")).upper() == "OPEN"
    )
    verdict.stats["security_findings_blocking"] = blocking


def gate(evidence_dir: Path, spec_path: Path, config: dict | None = None) -> Verdict:
    config = load_config() if config is None else config
    verdict = Verdict()
    if not spec_path.is_file():
        verdict.holds.append(f"R1: spec not found at {spec_path}")
        return verdict
    spec_acs = spec_acceptance_criteria(spec_path.read_text(encoding="utf-8"))
    if not spec_acs:
        verdict.holds.append(f"R1: spec {spec_path} has no acceptance criteria")
    evidence = load_evidence(evidence_dir, verdict)
    check_same_commit(evidence, verdict)
    if "trace" in evidence:
        check_trace(evidence["trace"], spec_acs, verdict)
    if "tests" in evidence:
        check_tests(evidence["tests"], spec_acs, verdict)
    if "security" in evidence:
        check_security(evidence["security"], verdict, bool(config.get("codemender_required", True)))
    return verdict


def to_markdown(verdict: Verdict) -> str:
    """PR comment body. Starts with a marker so the orchestrator can update it."""
    s = verdict.stats
    status = "PASS" if verdict.passed else "HOLD"
    lines = [
        "<!-- factory:pr-gate -->",
        f"## Factory gate: {status}",
        "",
        f"Commit `{str(s.get('head_sha', '?'))[:12]}`. Decided by `factory/pr_gate.py` (fixed rules, no LLM).",
        "",
        "| Check | Result |",
        "| :--- | :--- |",
        f"| Changes traced to acceptance criteria | {s.get('hunks_traced', 0)} traced, {s.get('hunks_untraced', 0)} untraced |",
        f"| Acceptance criteria with passing tests | {s.get('acs_tested', 0)} of {s.get('acs_total', 0)} tested, {s.get('tests_failed', 0)} failing |",
        f"| Security ({s.get('security_tool', 'unknown')}) | {s.get('security_findings_open', 0)} open, {s.get('security_findings_blocking', 0)} blocking |",
    ]
    if verdict.notices:
        lines += ["", "**Notices**", ""] + [f"- {n}" for n in verdict.notices]
    if verdict.holds:
        lines += ["", "**Why it holds**", ""] + [f"- {h}" for h in verdict.holds]
    if verdict.needs_person:
        lines += ["", "**Needs a person**", ""] + [f"- {n}" for n in verdict.needs_person]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic PR gate (no LLM).")
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("--spec", type=Path, required=True)
    out = parser.add_mutually_exclusive_group()
    out.add_argument("--json", action="store_true", help="print the verdict as JSON")
    out.add_argument("--markdown", action="store_true", help="print a PR comment body")
    args = parser.parse_args(argv)

    verdict = gate(args.evidence_dir, args.spec)
    if args.json:
        print(json.dumps(verdict.to_dict(), indent=2))
    elif args.markdown:
        print(to_markdown(verdict), end="")
    else:
        print("PASS" if verdict.passed else "HOLD")
        for hold in verdict.holds:
            print(f"  {hold}")
    return 0 if verdict.passed else 1


if __name__ == "__main__":
    sys.exit(main())
