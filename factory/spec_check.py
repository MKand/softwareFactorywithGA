"""Deterministic spec check. No LLM.

Checks that a spec follows specs/TEMPLATE.md: sections in order, IDs, Given/When/
Then acceptance criteria, citations to real input files, coverage of every
constraint, and that every pinned human decision is carried into the spec.

It checks form and traceability, not meaning. People own meaning.

Usage:
    python factory/spec_check.py specs/rush-orders/spec.md
    python factory/spec_check.py specs/rush-orders/spec.md --json

Exit code 0 when the spec passes, 1 when it fails.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REQUIRED_SECTIONS = [
    "Outcome",
    "Success metrics",
    "Constraints",
    "Edge cases",
    "Acceptance criteria",
    "API contract",
    "Open questions",
]

CITATION = re.compile(r"\[(inputs/[\w./-]+\.md|D-\d+)\]")
CONSTRAINT = re.compile(r"^- (C-\d+):\s*(.+)$")
EDGE_CASE = re.compile(r"^- (E-\d+):\s*(.+)$")
QUESTION = re.compile(r"^- (Q-\d+):\s*(.+)$")
AC_HEADING = re.compile(r"^### (AC-\d+):\s*\S")
DECISION = re.compile(r"^- (D-\d+):\s*(.+)$")
ID_REF = re.compile(r"\b([CD]-\d+)\b")


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return not self.errors


def split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Return section titles in order and the lines under each H2 heading."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    order: list[str] = []
    sections: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            order.append(current)
            sections[current] = []
        elif current is not None:
            sections[current].append(line.rstrip())
    return order, sections


def load_decisions(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    text = re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.DOTALL)
    found = {}
    for line in text.splitlines():
        m = DECISION.match(line.strip())
        if m:
            found[m.group(1)] = m.group(2)
    return found


def check_citations(item_id: str, line: str, root: Path, decisions: dict[str, str], report: Report) -> None:
    cites = CITATION.findall(line)
    if not cites:
        report.errors.append(f"{item_id}: no citation. Add [inputs/<file>.md] or [D-<n>].")
        return
    for cite in cites:
        if cite.startswith("inputs/") and not (root / cite).exists():
            report.errors.append(f"{item_id}: cites {cite}, which does not exist.")
        if cite.startswith("D-") and cite not in decisions:
            report.errors.append(f"{item_id}: cites {cite}, which is not in decisions.md.")


def parse_acceptance(lines: list[str], report: Report) -> dict[str, set[str]]:
    """Return AC ID -> set of C-/D- IDs it covers."""
    criteria: dict[str, list[str]] = {}
    current = None
    for line in lines:
        m = AC_HEADING.match(line)
        if m:
            current = m.group(1)
            criteria[current] = []
        elif current is not None and line.strip():
            criteria[current].append(line.strip())

    covers: dict[str, set[str]] = {}
    for ac_id, body in criteria.items():
        lowered = [b.lower() for b in body]
        for word in ("given", "when", "then"):
            if not any(b.startswith(f"- {word} ") for b in lowered):
                report.errors.append(f"{ac_id}: missing a '{word.capitalize()}' line.")
        cover_lines = [b for b in body if b.lower().startswith("- covers:")]
        if not cover_lines:
            report.errors.append(f"{ac_id}: missing a 'Covers:' line listing C- or D- IDs.")
            covers[ac_id] = set()
        else:
            covers[ac_id] = set(ID_REF.findall(" ".join(cover_lines)))
    if not criteria:
        report.errors.append("Acceptance criteria: no '### AC-<n>: <title>' entries found.")
    return covers


def check_spec(spec_path: Path, decisions_path: Path | None = None, root: Path | None = None) -> Report:
    report = Report()
    root = root or Path.cwd()
    decisions_path = decisions_path or spec_path.parent / "decisions.md"
    decisions = load_decisions(decisions_path)

    order, sections = split_sections(spec_path.read_text())

    # 1. Sections present, in order.
    missing = [s for s in REQUIRED_SECTIONS if s not in sections]
    for s in missing:
        report.errors.append(f"Missing section: '## {s}'.")
    present = [s for s in order if s in REQUIRED_SECTIONS]
    expected = [s for s in REQUIRED_SECTIONS if s in sections]
    if present != expected:
        report.errors.append(f"Sections out of order. Expected: {', '.join(REQUIRED_SECTIONS)}.")
    if missing:
        return report

    def body(name: str) -> list[str]:
        return [line for line in sections[name] if line.strip()]

    # 2. Outcome and metrics are not empty.
    for name in ("Outcome", "Success metrics", "API contract"):
        if not body(name):
            report.errors.append(f"Section '{name}' is empty.")

    # 3. Constraints: IDs and citations.
    constraints: dict[str, str] = {}
    for line in body("Constraints"):
        m = CONSTRAINT.match(line.strip())
        if not m:
            if line.strip().startswith("- "):
                report.errors.append(f"Constraint without an ID: '{line.strip()[:60]}'. Use '- C-<n>: ...'.")
            continue
        constraints[m.group(1)] = m.group(2)
        check_citations(m.group(1), line, root, decisions, report)
    if not constraints:
        report.errors.append("Constraints: no '- C-<n>: ...' entries found.")

    # 4. Edge cases: expected handling and citations.
    edge_count = 0
    for line in body("Edge cases"):
        m = EDGE_CASE.match(line.strip())
        if not m:
            continue
        edge_count += 1
        if "->" not in line and "→" not in line:
            report.errors.append(f"{m.group(1)}: no expected handling. Use '<situation> -> <handling>'.")
        check_citations(m.group(1), line, root, decisions, report)
    if edge_count == 0:
        report.errors.append("Edge cases: no '- E-<n>: ...' entries found.")

    # 5. Acceptance criteria: Given/When/Then and coverage.
    covers = parse_acceptance(sections["Acceptance criteria"], report)
    covered = set().union(*covers.values()) if covers else set()
    for ref in sorted(covered):
        if ref.startswith("C-") and ref not in constraints:
            report.errors.append(f"Acceptance criteria cover {ref}, which is not a constraint.")
    for c_id in constraints:
        if c_id not in covered:
            report.errors.append(f"{c_id}: not covered by any acceptance criterion.")

    # 6. Pinned decisions are carried into the spec.
    constraint_text = " ".join(constraints.values())
    for d_id in decisions:
        if f"[{d_id}]" not in constraint_text:
            report.errors.append(f"{d_id} (pinned decision): not cited by any constraint.")
        if d_id not in covered:
            report.errors.append(f"{d_id} (pinned decision): not covered by any acceptance criterion.")

    # 7. Open questions: IDs and citations (the section may be empty).
    question_count = 0
    for line in body("Open questions"):
        m = QUESTION.match(line.strip())
        if m:
            question_count += 1
            check_citations(m.group(1), line, root, decisions, report)

    report.stats = {
        "constraints": len(constraints),
        "edge_cases": edge_count,
        "acceptance_criteria": len(covers),
        "pinned_decisions": len(decisions),
        "open_questions": question_count,
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", type=Path)
    parser.add_argument("--decisions", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repo root for citation paths.")
    parser.add_argument("--json", action="store_true", help="Print a JSON report.")
    args = parser.parse_args(argv)

    report = check_spec(args.spec, args.decisions, args.root)
    if args.json:
        print(json.dumps({"passed": report.passed, "errors": report.errors, "stats": report.stats}, indent=2))
    else:
        status = "PASS" if report.passed else "FAIL"
        print(f"{status}: {args.spec}")
        for key, value in report.stats.items():
            print(f"  {key}: {value}")
        for err in report.errors:
            print(f"  - {err}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
