"""Package the write-spec skill as a ZIP for Gemini Enterprise / Gemini Agent.

The repo stays the single source of truth. This copies:
  .agents/skills/write-spec/SKILL.md -> SKILL.md
  factory/spec_check.py              -> scripts/spec_check.py
  specs/TEMPLATE.md                  -> references/TEMPLATE.md

It also writes dist/rush-orders-inputs.zip (inputs/ plus decisions.md) for the
presenter to attach in the chat.

Usage:
    python factory/package_skill.py
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "SKILL.md": ROOT / ".agents/skills/write-spec/SKILL.md",
    "scripts/spec_check.py": ROOT / "factory/spec_check.py",
    "references/TEMPLATE.md": ROOT / "specs/TEMPLATE.md",
}
DESCRIPTION_LIMIT = 1024  # Gemini Enterprise rejects longer frontmatter fields.


def frontmatter_field(text: str, key: str) -> str:
    head = text.split("---")[1]
    for line in head.splitlines():
        if line.startswith(f"{key}:"):
            return line.split(":", 1)[1].strip()
    return ""


def main() -> int:
    skill = FILES["SKILL.md"].read_text()
    for key in ("name", "description"):
        value = frontmatter_field(skill, key)
        if not value:
            print(f"SKILL.md is missing '{key}' in its frontmatter.")
            return 1
        if len(value) > DESCRIPTION_LIMIT:
            print(f"SKILL.md '{key}' is {len(value)} characters; the limit is {DESCRIPTION_LIMIT}.")
            return 1

    write_zip(ROOT / "dist" / "write-spec.zip", FILES)

    # The inputs bundle the presenter attaches in the chat. Keeps the inputs/
    # folder name so citations like [inputs/ticket.md] resolve.
    bundle = {f"inputs/{p.name}": p for p in sorted((ROOT / "inputs").glob("*.md"))}
    bundle["decisions.md"] = ROOT / "specs/rush-orders/decisions.md"
    write_zip(ROOT / "dist" / "rush-orders-inputs.zip", bundle)
    return 0


def write_zip(out: Path, files: dict[str, Path]) -> None:
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, src in files.items():
            zf.write(src, arcname)
    print(f"Wrote {out.relative_to(ROOT)}:")
    for arcname in files:
        print(f"  {arcname}")


if __name__ == "__main__":
    sys.exit(main())
