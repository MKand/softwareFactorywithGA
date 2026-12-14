"""Tests for factory/spec_check.py."""

from pathlib import Path

import pytest

from factory.spec_check import check_spec

ROOT = Path(__file__).resolve().parents[1]

GOOD_SPEC = """# Spec: Rush orders

## Outcome

Rush orders ship first without breaking other clients' delivery promises.

## Success metrics

- 95% of rush orders placed before 14:00 ship the same day [inputs/ticket.md]
- Late-delivery complaints from other clients go down [inputs/support-notes.md]

## Constraints

- C-1: Only callers with `orders:rush` may mark an order as rush [inputs/security-policy.md]
- C-2: Rush orders use at most 20% of total daily capacity [D-1]

## Edge cases

- E-1: Rush cap reached mid-day -> new rush orders queue as normal orders [D-1]

## Acceptance criteria

### AC-1: Permission required

- Given a caller without `orders:rush`
- When they create a rush order
- Then the API returns 403
- Covers: C-1

### AC-2: Cap enforced

- Given 400 rush orders already scheduled today
- When another rush order arrives
- Then it is scheduled as a normal order
- Covers: C-2, D-1

## API contract

`POST /orders` accepts `"rush": true`.

## Open questions

- Q-1: Is the cap per day or per shift? [inputs/ops-capacity.md]

## Sources

- inputs/ticket.md: used
- inputs/ops-capacity.md: used
- inputs/security-policy.md: used
- inputs/support-notes.md: used
- inputs/current-system.md: not relevant (test fixture covers other sources)
"""

DECISIONS = "- D-1: Rush orders may use at most 20% of total daily capacity. (Ops lead, 2026-12-08)\n"


def write(tmp_path: Path, spec: str, decisions: str = DECISIONS) -> Path:
    spec_path = tmp_path / "spec.md"
    spec_path.write_text(spec)
    (tmp_path / "decisions.md").write_text(decisions)
    return spec_path


def errors_for(tmp_path: Path, spec: str, decisions: str = DECISIONS) -> list[str]:
    return check_spec(write(tmp_path, spec, decisions), root=ROOT).errors


def test_good_spec_passes(tmp_path):
    report = check_spec(write(tmp_path, GOOD_SPEC), root=ROOT)
    assert report.passed, report.errors
    assert report.stats["acceptance_criteria"] == 2
    assert report.stats["pinned_decisions"] == 1


def test_missing_section_fails(tmp_path):
    spec = GOOD_SPEC.replace("## Edge cases", "## Risks")
    assert any("Missing section: '## Edge cases'" in e for e in errors_for(tmp_path, spec))


def test_sections_out_of_order_fail(tmp_path):
    spec = GOOD_SPEC.replace("## Outcome", "## TMP").replace("## Success metrics", "## Outcome").replace("## TMP", "## Success metrics")
    assert any("out of order" in e for e in errors_for(tmp_path, spec))


def test_constraint_without_citation_fails(tmp_path):
    spec = GOOD_SPEC.replace(" [inputs/security-policy.md]", "")
    assert any("C-1: no citation" in e for e in errors_for(tmp_path, spec))


def test_citation_to_missing_file_fails(tmp_path):
    spec = GOOD_SPEC.replace("inputs/security-policy.md", "inputs/made-up.md")
    assert any("does not exist" in e for e in errors_for(tmp_path, spec))


def test_acceptance_criterion_missing_then_fails(tmp_path):
    spec = GOOD_SPEC.replace("- Then the API returns 403\n", "")
    assert any("AC-1: missing a 'Then' line" in e for e in errors_for(tmp_path, spec))


def test_uncovered_constraint_fails(tmp_path):
    spec = GOOD_SPEC.replace("- Covers: C-1", "- Covers: C-2")
    assert any("C-1: not covered" in e for e in errors_for(tmp_path, spec))


def test_edge_case_without_handling_fails(tmp_path):
    spec = GOOD_SPEC.replace("mid-day -> new rush orders queue as normal orders", "mid-day")
    assert any("E-1: no expected handling" in e for e in errors_for(tmp_path, spec))


def test_pinned_decision_must_reach_the_spec(tmp_path):
    decisions = DECISIONS + "- D-2: Rush orders placed after 14:00 ship next day. (Ops lead, 2026-12-08)\n"
    errors = errors_for(tmp_path, GOOD_SPEC, decisions)
    assert any("D-2 (pinned decision): not cited" in e for e in errors)
    assert any("D-2 (pinned decision): not covered" in e for e in errors)


def test_citing_unknown_decision_fails(tmp_path):
    errors = errors_for(tmp_path, GOOD_SPEC, decisions="")
    assert any("cites D-1, which is not in decisions.md" in e for e in errors)


def test_undeclared_input_fails(tmp_path):
    spec = GOOD_SPEC.replace("- inputs/support-notes.md: used\n", "")
    errors = errors_for(tmp_path, spec)
    assert any("inputs/support-notes.md: not declared under Sources" in e for e in errors)


def test_declared_used_but_not_cited_fails(tmp_path):
    spec = GOOD_SPEC.replace("- Late-delivery complaints from other clients go down [inputs/support-notes.md]\n", "")
    errors = errors_for(tmp_path, spec)
    assert any("inputs/support-notes.md: declared as used but never cited" in e for e in errors)


def test_source_ruled_out_needs_reason(tmp_path):
    spec = GOOD_SPEC.replace("- Late-delivery complaints from other clients go down [inputs/support-notes.md]\n", "")
    no_reason = spec.replace("- inputs/support-notes.md: used", "- inputs/support-notes.md: not relevant")
    assert any("without a reason" in e for e in errors_for(tmp_path, no_reason))
    with_reason = spec.replace("- inputs/support-notes.md: used", "- inputs/support-notes.md: not relevant (repeats the ticket)")
    assert errors_for(tmp_path, with_reason) == []


def test_required_source_type_missing_fails(tmp_path):
    spec_path = write(tmp_path, GOOD_SPEC)
    report = check_spec(spec_path, root=ROOT, required=["ticket", "ops-capacity", "support-notes", "security-policy"])
    assert report.passed, report.errors
    report = check_spec(spec_path, root=ROOT, required=["ticket", "pricing-rules"])
    assert any("Required source 'pricing-rules' is missing" in e for e in report.errors)


@pytest.mark.parametrize("decisions", ["", "<!-- - D-1: commented out -->\n"])
def test_spec_without_decisions_can_pass(tmp_path, decisions):
    spec = GOOD_SPEC.replace("- C-2: Rush orders use at most 20% of total daily capacity [D-1]\n", "")
    spec = spec.replace("[D-1]", "[inputs/ops-capacity.md]").replace("- Covers: C-2, D-1", "- Covers: C-1")
    assert errors_for(tmp_path, spec, decisions) == []


def test_native_datastore_citations_pass(tmp_path):
    spec = (
        GOOD_SPEC
        .replace("inputs/ticket.md", "github:issue#1")
        .replace("inputs/ops-capacity.md", "bq:warehouse_ops.capacity")
        .replace("inputs/support-notes.md", "bq:warehouse_ops.client_slas")
        .replace("inputs/security-policy.md", "gdoc:security-policy")
        .replace("inputs/current-system.md", "github:main")
    )
    spec_path = write(tmp_path, spec)
    decisions_path = tmp_path / "decisions.md"
    decisions_path.write_text(DECISIONS)
    report = check_spec(
        spec_path,
        decisions_path,
        root=tmp_path,
        required=["github:issue#1", "bq:warehouse_ops.capacity", "bq:warehouse_ops.client_slas", "gdoc:security-policy"],
    )
    assert report.passed, report.errors

