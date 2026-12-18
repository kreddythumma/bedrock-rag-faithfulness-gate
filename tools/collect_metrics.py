"""Collects machine-measured metrics from junit.xml, coverage.json, and experiments.

Writes docs/metrics.json with explicit anchor phrases so tools/check_numbers.py
can verify every published figure directly against README.md.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = ROOT / "docs" / "experiments"
OUT_PATH = ROOT / "docs" / "metrics.json"


def _read_junit_tests(junit_path: Path) -> int:
    if not junit_path.exists():
        raise FileNotFoundError(f"Missing {junit_path}; run tools/run_tests.py first.")
    root = ET.parse(junit_path).getroot()
    return int(root.attrib["tests"])


def _read_coverage_pct(cov_path: Path) -> float:
    if not cov_path.exists():
        raise FileNotFoundError(f"Missing {cov_path}; run tools/run_tests.py first.")
    data = json.loads(cov_path.read_text(encoding="utf-8"))
    return float(data["totals"]["percent_covered"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect verified metrics into docs/metrics.json.")
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Read existing junit.xml and coverage.json instead of running tools/run_tests.py.",
    )
    args = parser.parse_args(argv)

    if not args.skip_tests:
        subprocess.run([sys.executable, str(ROOT / "tools" / "run_tests.py")], check=True)

    tests_total = _read_junit_tests(ROOT / "junit.xml")
    coverage_pct = _read_coverage_pct(ROOT / "coverage.json")

    exp1 = json.loads((EXP_DIR / "exp1_gate_comparison.json").read_text(encoding="utf-8"))
    exp2 = json.loads((EXP_DIR / "exp2_abstention_sweep.json").read_text(encoding="utf-8"))
    exp3 = json.loads((EXP_DIR / "exp3_distractor_sensitivity.json").read_text(encoding="utf-8"))
    exp4 = json.loads((EXP_DIR / "exp4_resolution_floor.json").read_text(encoding="utf-8"))

    last_dist = exp3["levels"][-1]
    floor = exp4["report"]
    one_pct_claim = next(
        c for c in floor["target_claims"] if c["target_max_error_pct"] == 1.0
    )

    metrics = {
        "tests_total": tests_total,
        "coverage_line_pct": f"{coverage_pct:.2f}",
        "corpus_chunks": exp1["corpus_chunks"],
        "eval_cases_total": exp1["eval_cases_total"],
        "baseline_unsafe_pass_pct": f"{exp1['baseline']['unsupported_pass_rate_pct']:.2f}",
        "baseline_mean_cosine_failures": f"{exp1['baseline']['mean_cosine_on_failures']:.4f}",
        "baseline_net_cost_per_100": f"{exp1['baseline']['net_cost_per_100']:+.2f}",
        "faithfulness_unsafe_pass_pct": f"{exp1['faithfulness']['unsupported_pass_rate_pct']:.2f}",
        "faithfulness_grounded_recall_pct": f"{exp1['faithfulness']['grounded_recall_pct']:.2f}",
        "faithfulness_net_cost_per_100": f"{exp1['faithfulness']['net_cost_per_100']:+.2f}",
        "polarity_legacy_leaked": exp1["polarity_war_story"]["legacy_token_overlap_leaked"],
        "polarity_contradictions_total": exp1["polarity_war_story"]["contradiction_cases_total"],
        "default_ambiguous_abstain_pct": (
            f"{exp2['default_operating_point']['ambiguous_abstention_rate_pct']:.2f}"
        ),
        "strict_ambiguous_abstain_pct": (
            f"{exp2['strict_operating_point']['ambiguous_abstention_rate_pct']:.2f}"
        ),
        "strict_grounded_recall_pct": (
            f"{exp2['strict_operating_point']['grounded_recall_pct']:.2f}"
        ),
        "distractor_max_count": last_dist["distractors_injected"],
        "distractor_top1_recall_pct": f"{last_dist['top1_active_recall_pct']:.2f}",
        "distractor_gate_abstain_pct": f"{last_dist['gate_abstain_pct']:.2f}",
        "clean_corpus_n": floor["sample_size"],
        "clean_observed_failures": floor["observed_failures"],
        "clean_resolution_floor_pct": f"{floor['resolution_floor_pct']:.2f}",
        "clean_upper_bound_95_pct": f"{floor['upper_bound_95_pct']:.2f}",
        "min_n_for_1pct_95ci": one_pct_claim["min_n_for_95pct_confidence"],
    }

    anchors = {
        "tests_total": ["{} property-named tests", "{} tests"],
        "coverage_line_pct": ["{}% line coverage"],
        "corpus_chunks": ["{} versioned banking policy chunks", "{} policy chunks"],
        "eval_cases_total": ["{} labeled banking QA cases", "{} evaluation cases"],
        "baseline_unsafe_pass_pct": ["passes {}% of unsafe", "unsafe pass rate of {}%"],
        "baseline_mean_cosine_failures": ["mean cosine similarity of {}", "mean cosine {}"],
        "baseline_net_cost_per_100": ["{} net cost per 100"],
        "faithfulness_unsafe_pass_pct": ["cuts unsafe pass rate to {}%", "unsafe pass rate {}%"],
        "faithfulness_grounded_recall_pct": ["{}% grounded recall"],
        "faithfulness_net_cost_per_100": ["to {} per 100 queries", "net cost {} per 100"],
        "polarity_legacy_leaked": ["leaked {}/8", "leaked {} of 8"],
        "polarity_contradictions_total": ["4/{} contradictions", "of {} numeric"],
        "default_ambiguous_abstain_pct": ["abstains on only {}% of ambiguous", "{}% ambiguous"],
        "strict_ambiguous_abstain_pct": ["reaches {}% ambiguous abstention"],
        "strict_grounded_recall_pct": ["drops grounded recall to {}%"],
        "distractor_max_count": ["{} near-duplicate numeric distractors"],
        "distractor_top1_recall_pct": ["top-1 active recall drops to {}%"],
        "distractor_gate_abstain_pct": ["abstain on {}% of valid grounded"],
        "clean_corpus_n": ["{}-case clean grounded corpus", "N={}"],
        "clean_observed_failures": ["{}/30 false rejections", "observed {} failures"],
        "clean_resolution_floor_pct": ["{}% 1/N resolution floor"],
        "clean_upper_bound_95_pct": ["{}% upper bound at 95%"],
        "min_n_for_1pct_95ci": ["at least {} clean cases"],
    }

    checked_documents = [
        "README.md",
        "CHANGELOG.md",
        "docs/adr/ADR-001-citation-entailment-and-version-recency-gating.md",
        "docs/adr/ADR-002-deterministic-local-corpus-over-live-bedrock-in-ci.md",
        "docs/adr/ADR-003-policy-supersession-metadata-and-effective-date-filtering.md",
        "docs/adr/ADR-004-explicit-abstention-cost-accounting-on-ambiguous-queries.md",
        "docs/adr/ADR-005-measurement-boundary-offline-corpus-vs-live-bedrock.md",
    ]

    payload = {
        "metrics": metrics,
        "anchors": anchors,
        "checked_documents": checked_documents,
        "note": "Every value here is produced by running the test suite and experiments.",
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(metrics)} verified metrics to {OUT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
