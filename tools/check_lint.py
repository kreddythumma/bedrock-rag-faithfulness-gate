"""Zero-dependency Python linter enforcing AST syntax validity and <= 100 char lines.

Scans all Python files under src/, tests/, experiments/, and tools/ so CI and
local verification enforce consistent formatting without external lint binaries.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = ("src", "tests", "experiments", "tools")
MAX_LINE_LEN = 100


def main() -> int:
    violations: list[str] = []
    checked_files = 0

    for rel_dir in SCAN_DIRS:
        base = ROOT / rel_dir
        if not base.exists():
            continue
        for py_file in sorted(base.rglob("*.py")):
            checked_files += 1
            rel = str(py_file.relative_to(ROOT)).replace("\\", "/")
            text = py_file.read_text(encoding="utf-8")
            try:
                ast.parse(text, filename=rel)
            except SyntaxError as exc:
                violations.append(f"{rel}:{exc.lineno}: SyntaxError: {exc.msg}")
                continue
            for idx, line in enumerate(text.splitlines(), start=1):
                if len(line) > MAX_LINE_LEN:
                    violations.append(
                        f"{rel}:{idx}: line length {len(line)} exceeds {MAX_LINE_LEN}"
                    )
                if line.endswith(" ") or line.endswith("\t"):
                    violations.append(f"{rel}:{idx}: trailing whitespace")

    if violations:
        for item in violations:
            print(item, file=sys.stderr)
        print(f"Lint failed with {len(violations)} violation(s) across {checked_files} files.")
        return 1

    print(f"Lint passed: {checked_files} Python files checked (max line length {MAX_LINE_LEN}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
