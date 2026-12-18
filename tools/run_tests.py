"""Zero-dependency stdlib unittest runner with AST-based line coverage.

Runs unittest discovery inside ``trace.Trace.runfunc`` so both module import
lines and runtime execution lines under ``src/`` are measured deterministically,
emitting ``junit.xml`` and ``coverage.json`` without requiring pytest.
"""

from __future__ import annotations

import ast
import json
import os
import sys
import time
import trace
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
TESTS_DIR = ROOT / "tests"
MIN_COVERAGE_PCT = 95.0


def _executable_lines(py_file: Path) -> set[int]:
    """Return executable statement line numbers via AST, excluding docstrings."""
    source = py_file.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_file))
    doc_lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                doc_node = node.body[0]
                start = getattr(doc_node, "lineno", 0)
                end = getattr(doc_node, "end_lineno", start)
                doc_lines.update(range(start, end + 1))

    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and not isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            lineno = getattr(node, "lineno", None)
            if lineno is not None and lineno not in doc_lines:
                # Skip `if __name__ == "__main__":` guard blocks
                if isinstance(node, ast.If) and _is_main_guard(node):
                    continue
                lines.add(lineno)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            lineno = getattr(node, "lineno", None)
            if lineno is not None:
                lines.add(lineno)
    # Remove lines inside `if __name__ == "__main__":` body
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and _is_main_guard(node):
            start = getattr(node, "lineno", 0)
            end = getattr(node, "end_lineno", start)
            lines.difference_update(range(start, end + 1))
    return lines


def _is_main_guard(node: ast.If) -> bool:
    test = node.test
    if (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and len(test.comparators) == 1
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    ):
        return True
    return False


def _write_junit(result: unittest.TestResult, elapsed: float, out_path: Path) -> None:
    suite = ET.Element(
        "testsuite",
        attrib={
            "name": "bedrock-rag-faithfulness-gate",
            "tests": str(result.testsRun),
            "failures": str(len(result.failures)),
            "errors": str(len(result.errors)),
            "skipped": str(len(result.skipped)),
            "time": f"{elapsed:.4f}",
        },
    )
    for test, tb in result.failures:
        tc = ET.SubElement(suite, "testcase", attrib={"name": str(test)})
        fail = ET.SubElement(tc, "failure", attrib={"message": "assertion failure"})
        fail.text = tb
    for test, tb in result.errors:
        tc = ET.SubElement(suite, "testcase", attrib={"name": str(test)})
        err = ET.SubElement(tc, "error", attrib={"message": "runtime error"})
        err.text = tb
    tree = ET.ElementTree(suite)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)


def main() -> int:
    sys.path.insert(0, str(SRC_DIR))
    # Remove already-imported package modules so tracer records import-time lines too
    for mod_name in list(sys.modules):
        if mod_name == "bedrock_rag_faithfulness_gate" or mod_name.startswith(
            "bedrock_rag_faithfulness_gate."
        ):
            del sys.modules[mod_name]

    tracer = trace.Trace(count=True, trace=False)
    start_t = time.monotonic()

    def _run() -> unittest.TestResult:
        loader = unittest.TestLoader()
        suite = loader.discover(str(TESTS_DIR), pattern="test_*.py")
        runner = unittest.TextTestRunner(verbosity=1)
        return runner.run(suite)

    result = tracer.runfunc(_run)
    elapsed = time.monotonic() - start_t

    counts = tracer.results().counts
    hit_by_file: dict[str, set[int]] = {}
    for (filename, lineno), count in counts.items():
        if count > 0:
            norm = os.path.realpath(filename)
            hit_by_file.setdefault(norm, set()).add(lineno)

    file_stats: dict[str, dict[str, object]] = {}
    total_exec = 0
    total_hit = 0
    for py_file in sorted(SRC_DIR.rglob("*.py")):
        real = os.path.realpath(str(py_file))
        exec_lines = _executable_lines(py_file)
        hits = hit_by_file.get(real, set()) & exec_lines
        missing = sorted(exec_lines - hits)
        pct = round(100.0 * len(hits) / len(exec_lines), 2) if exec_lines else 100.0
        rel = str(py_file.relative_to(ROOT)).replace("\\", "/")
        file_stats[rel] = {
            "executable_lines": len(exec_lines),
            "covered_lines": len(hits),
            "line_pct": pct,
            "missing_lines": missing,
        }
        total_exec += len(exec_lines)
        total_hit += len(hits)

    overall_pct = round(100.0 * total_hit / total_exec, 2) if total_exec else 100.0
    _write_junit(result, elapsed, ROOT / "junit.xml")
    cov_payload = {
        "totals": {
            "executable_lines": total_exec,
            "covered_lines": total_hit,
            "percent_covered": overall_pct,
        },
        "files": file_stats,
    }
    (ROOT / "coverage.json").write_text(json.dumps(cov_payload, indent=2) + "\n", encoding="utf-8")

    print(
        f"Tests run: {result.testsRun} | Failures: {len(result.failures)} | "
        f"Errors: {len(result.errors)} | Line coverage: {overall_pct:.2f}% "
        f"({total_hit}/{total_exec})"
    )
    if not result.wasSuccessful():
        return 1
    if overall_pct < MIN_COVERAGE_PCT:
        print(
            f"Coverage {overall_pct:.2f}% is below required floor {MIN_COVERAGE_PCT:.1f}%",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
