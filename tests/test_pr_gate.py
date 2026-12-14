"""Tests for factory/pr_gate.py."""

import json
from pathlib import Path

import pytest

from factory.pr_gate import gate, main, to_markdown

SPEC = """# Spec: Rush orders

## Acceptance criteria

### AC-1: Permission required

- Given a caller without `orders:rush`
- Then the API returns 403

### AC-2: Cap enforced

- Given rush orders already use 20% of the day's capacity
- Then the next rush order is queued as a normal order
"""

SHA = "abc123def4567890"


def good_evidence() -> dict[str, dict]:
    return {
        "trace": {
            "kind": "trace",
            "pr": 7,
            "head_sha": SHA,
            "traced": [
                {"file": "app/main.py", "lines": "40-62", "ac": ["AC-1", "AC-2"]},
                {"file": "tests/test_rush.py", "lines": "1-80", "ac": ["AC-1", "AC-2"]},
            ],
            "untraced": [],
            "decision_changes": [],
        },
        "tests": {
            "kind": "tests",
            "pr": 7,
            "head_sha": SHA,
            "results": [
                {"ac": "AC-1", "test": "tests/test_rush.py::test_needs_permission", "status": "pass"},
                {"ac": "AC-2", "test": "tests/test_rush.py::test_cap", "status": "pass"},
            ],
        },
        "security": {
            "kind": "security",
            "pr": 7,
            "head_sha": SHA,
            "tool": "codemender",
            "findings": [
                {"id": "F-1", "severity": "LOW", "status": "OPEN", "file": "app/main.py", "title": "Verbose log"}
            ],
        },
    }


def write(tmp_path: Path, evidence: dict[str, dict], spec: str = SPEC) -> tuple[Path, Path]:
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir()
    for kind, data in evidence.items():
        (evidence_dir / f"{kind}.json").write_text(json.dumps(data), encoding="utf-8")
    spec_path = tmp_path / "spec.md"
    spec_path.write_text(spec, encoding="utf-8")
    return evidence_dir, spec_path


STRICT = {"codemender_required": True}


def run(tmp_path: Path, evidence: dict[str, dict], spec: str = SPEC, config: dict = STRICT):
    return gate(*write(tmp_path, evidence, spec), config=config)


def test_good_evidence_passes(tmp_path):
    verdict = run(tmp_path, good_evidence())
    assert verdict.passed, verdict.holds
    assert verdict.stats["acs_tested"] == 2
    assert verdict.stats["security_findings_blocking"] == 0


def test_missing_evidence_holds(tmp_path):
    evidence = good_evidence()
    del evidence["security"]
    verdict = run(tmp_path, evidence)
    assert any("missing security.json" in h for h in verdict.holds)


def test_wrong_kind_holds(tmp_path):
    evidence = good_evidence()
    evidence["tests"]["kind"] = "trace"
    verdict = run(tmp_path, evidence)
    assert any(h.startswith("R1") and "tests.json" in h for h in verdict.holds)


def test_evidence_for_different_commits_holds(tmp_path):
    evidence = good_evidence()
    evidence["tests"]["head_sha"] = "0000000"
    verdict = run(tmp_path, evidence)
    assert any("different commits" in h for h in verdict.holds)


def test_untraced_hunk_holds(tmp_path):
    evidence = good_evidence()
    evidence["trace"]["untraced"] = [{"file": "app/store.py", "lines": "10-12", "reason": "new discount logic"}]
    verdict = run(tmp_path, evidence)
    assert any(h.startswith("R2") and "app/store.py" in h for h in verdict.holds)


def test_trace_to_unknown_ac_holds(tmp_path):
    evidence = good_evidence()
    evidence["trace"]["traced"][0]["ac"] = ["AC-9"]
    verdict = run(tmp_path, evidence)
    assert any("AC-9" in h for h in verdict.holds)


def test_changing_a_pinned_decision_needs_a_person(tmp_path):
    evidence = good_evidence()
    evidence["trace"]["decision_changes"] = [
        {"decision": "D-1", "file": "app/main.py", "summary": "cap applied per shift, not per day"}
    ]
    verdict = run(tmp_path, evidence)
    assert not verdict.passed
    assert any(h.startswith("R3") and "D-1" in h for h in verdict.holds)
    assert verdict.needs_person == ["D-1 owner must confirm or reject the change"]


def test_same_decision_changed_twice_asks_the_owner_once(tmp_path):
    evidence = good_evidence()
    evidence["trace"]["decision_changes"] = [
        {"decision": "D-1", "file": "app/store.py", "summary": "cap per shift"},
        {"decision": "D-1", "file": "app/main.py", "summary": "error says per shift"},
    ]
    verdict = run(tmp_path, evidence)
    assert sum(h.startswith("R3") for h in verdict.holds) == 2
    assert verdict.needs_person == ["D-1 owner must confirm or reject the change"]


def test_failing_test_holds(tmp_path):
    evidence = good_evidence()
    evidence["tests"]["results"][1]["status"] = "fail"
    verdict = run(tmp_path, evidence)
    assert any(h.startswith("R4") and "AC-2" in h and "fail" in h for h in verdict.holds)


def test_untested_ac_holds(tmp_path):
    evidence = good_evidence()
    evidence["tests"]["results"] = evidence["tests"]["results"][:1]
    verdict = run(tmp_path, evidence)
    assert "R4: AC-2 has no test" in verdict.holds


@pytest.mark.parametrize("severity", ["HIGH", "CRITICAL", "", "SEVERE"])
def test_blocking_or_unrated_security_finding_holds(tmp_path, severity):
    evidence = good_evidence()
    evidence["security"]["findings"].append(
        {"id": "F-2", "severity": severity, "status": "OPEN", "file": "app/main.py", "title": "SQL injection"}
    )
    verdict = run(tmp_path, evidence)
    assert any(h.startswith("R5") and "F-2" in h for h in verdict.holds)


@pytest.mark.parametrize("tool", ["agent-review", "", None])
def test_security_scan_must_be_codemender(tmp_path, tool):
    evidence = good_evidence()
    if tool is None:
        del evidence["security"]["tool"]
    else:
        evidence["security"]["tool"] = tool
    verdict = run(tmp_path, evidence)
    assert any(h.startswith("R5") and "must be CodeMender" in h for h in verdict.holds)


def test_rehearsal_mode_allows_agent_review_but_says_so(tmp_path):
    evidence = good_evidence()
    evidence["security"]["tool"] = "agent-review"
    verdict = run(tmp_path, evidence, config={"codemender_required": False})
    assert verdict.passed, verdict.holds
    assert any("REHEARSAL" in n for n in verdict.notices)
    assert "REHEARSAL" in to_markdown(verdict)


def test_rehearsal_mode_still_needs_a_scan(tmp_path):
    evidence = good_evidence()
    evidence["security"]["tool"] = "unavailable"
    verdict = run(tmp_path, evidence, config={"codemender_required": False})
    assert "R5: no security scan was run" in verdict.holds


def test_rehearsal_mode_still_holds_on_high_findings(tmp_path):
    evidence = good_evidence()
    evidence["security"]["tool"] = "agent-review"
    evidence["security"]["findings"].append(
        {"id": "F-9", "severity": "HIGH", "status": "OPEN", "file": "app/main.py", "title": "Missing check"}
    )
    verdict = run(tmp_path, evidence, config={"codemender_required": False})
    assert any(h.startswith("R5") and "F-9" in h for h in verdict.holds)


def test_fixed_high_finding_does_not_hold(tmp_path):
    evidence = good_evidence()
    evidence["security"]["findings"].append(
        {"id": "F-3", "severity": "HIGH", "status": "FIXED", "file": "app/main.py", "title": "Fixed"}
    )
    assert run(tmp_path, evidence).passed


def test_spec_without_acceptance_criteria_holds(tmp_path):
    verdict = run(tmp_path, good_evidence(), spec="# Spec\n\nNothing here.\n")
    assert any("no acceptance criteria" in h for h in verdict.holds)


def test_markdown_has_marker_and_reasons(tmp_path):
    evidence = good_evidence()
    evidence["trace"]["decision_changes"] = [{"decision": "D-1", "file": "app/main.py", "summary": "per shift"}]
    body = to_markdown(run(tmp_path, evidence))
    assert body.startswith("<!-- factory:pr-gate -->")
    assert "## Factory gate: HOLD" in body
    assert "Needs a person" in body


def test_exit_codes(tmp_path):
    evidence_dir, spec_path = write(tmp_path, good_evidence())
    assert main([str(evidence_dir), "--spec", str(spec_path)]) == 0
    (evidence_dir / "tests.json").unlink()
    assert main([str(evidence_dir), "--spec", str(spec_path)]) == 1
