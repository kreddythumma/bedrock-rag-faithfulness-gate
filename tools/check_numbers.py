"""Verifies every anchored metric in docs/metrics.json directly against README.md.

Normalizes whitespace in README.md so short anchor phrases survive markdown
line wrapping, verifies that CHANGELOG.md and all listed ADRs exist on disk,
and fails with exit code 1 if any published figure drifts from docs/metrics.json.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = ROOT / "docs" / "metrics.json"


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def main() -> int:
    if not METRICS_PATH.exists():
        print(f"ERROR: {METRICS_PATH} not found.", file=sys.stderr)
        return 1

    payload = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics: dict[str, object] = payload["metrics"]
    anchors: dict[str, list[str]] = payload["anchors"]
    checked_docs: list[str] = payload["checked_documents"]

    failures: list[str] = []

    for rel_doc in checked_docs:
        doc_path = ROOT / rel_doc
        if not doc_path.exists():
            failures.append(f"Missing required document: {rel_doc}")

    readme_path = ROOT / "README.md"
    if not readme_path.exists():
        print("ERROR: README.md not found.", file=sys.stderr)
        return 1

    readme_norm = _normalize_whitespace(readme_path.read_text(encoding="utf-8"))

    matched_count = 0
    for key, value in metrics.items():
        patterns = anchors.get(key)
        if not patterns:
            failures.append(f"Metric {key!r} has no anchor phrases defined in docs/metrics.json")
            continue
        rendered = [pat.format(value) for pat in patterns]
        if any(phrase in readme_norm for phrase in rendered):
            matched_count += 1
        else:
            failures.append(
                f"Metric {key}={value!r} not found in README.md via any anchor: {rendered}"
            )

    if failures:
        for msg in failures:
            print(f"RECEIPTS FAIL: {msg}", file=sys.stderr)
        return 1

    print(
        f"Receipts verified: {matched_count}/{len(metrics)} anchored metrics matched "
        f"directly in README.md; {len(checked_docs)} tracked documents present."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
