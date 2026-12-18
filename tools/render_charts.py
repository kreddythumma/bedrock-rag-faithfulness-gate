"""Generates labelled matplotlib evidence charts from docs/experiments/*.json.

Reads only committed experiment JSON receipts so every visual matches the
machine-checked numbers in docs/metrics.json and README.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = ROOT / "docs" / "experiments"
CHARTS_DIR = ROOT / "docs" / "charts"


def render_exp1_chart() -> Path:
    data = json.loads((EXP_DIR / "exp1_gate_comparison.json").read_text(encoding="utf-8"))
    base = data["baseline"]
    gate = data["faithfulness"]

    labels = [
        "Unsafe Pass\n(All 26)",
        "Superseded\nPass (10)",
        "Contradiction\nPass (8)",
        "Grounded\nRecall (14)",
    ]
    base_vals = [
        base["unsupported_pass_rate_pct"],
        base["superseded_pass_rate_pct"],
        base["contradiction_pass_rate_pct"],
        base["grounded_recall_pct"],
    ]
    gate_vals = [
        gate["unsupported_pass_rate_pct"],
        gate["superseded_pass_rate_pct"],
        gate["contradiction_pass_rate_pct"],
        gate["grounded_recall_pct"],
    ]

    x = list(range(len(labels)))
    w = 0.35
    fig, ax = plt.subplots(figsize=(8.6, 4.6), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    b1 = ax.bar(
        [i - w / 2 for i in x],
        base_vals,
        w,
        label="Baseline Cosine Gate (>=0.35)",
        color="#DC2626",
    )
    b2 = ax.bar(
        [i + w / 2 for i in x],
        gate_vals,
        w,
        label="Faithfulness Gate (Policy 2026.1)",
        color="#059669",
    )

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + 2.0,
                f"{h:.1f}%",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    ax.set_ylabel("Rate (%)")
    ax.set_ylim(0, 118)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_title(
        "Exp 1: Baseline Cosine Gate vs Faithfulness Gate (48 Banking Cases, ref=2026-06-01)",
        fontsize=11,
        fontweight="bold",
    )
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()

    out = CHARTS_DIR / "exp1_gate_comparison.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def render_exp2_chart() -> Path:
    data = json.loads((EXP_DIR / "exp2_abstention_sweep.json").read_text(encoding="utf-8"))
    sweep = data["sweep"]
    xs = [p["threshold"] for p in sweep]
    abstain = [p["ambiguous_abstention_rate_pct"] for p in sweep]
    recall = [p["grounded_recall_pct"] for p in sweep]

    fig, ax = plt.subplots(figsize=(8.6, 4.6), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    ax.plot(
        xs,
        abstain,
        marker="o",
        linewidth=2.4,
        color="#D97706",
        label="Ambiguous Query Abstention (%)",
    )
    ax.plot(
        xs,
        recall,
        marker="s",
        linewidth=2.4,
        color="#2563EB",
        label="Grounded Active Recall (%)",
    )
    ax.axvline(
        data["configured_max_ambiguity_gap"],
        color="#059669",
        linestyle="--",
        linewidth=1.6,
        label="Configured policy gap (0.05)",
    )

    ax.set_xlabel("max_ambiguity_gap (top-1 minus top-2 cosine similarity)")
    ax.set_ylabel("Rate (%)")
    ax.set_ylim(-5, 112)
    ax.set_title(
        "Exp 2: Ambiguous Abstention Gain vs Grounded Recall Cost (48 Banking Cases)",
        fontsize=11,
        fontweight="bold",
    )
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend(loc="lower left", frameon=True)
    fig.tight_layout()

    out = CHARTS_DIR / "exp2_abstention_tradeoff.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def render_exp3_chart() -> Path:
    data = json.loads((EXP_DIR / "exp3_distractor_sensitivity.json").read_text(encoding="utf-8"))
    levels = data["levels"]
    xs = [row["distractors_injected"] for row in levels]
    top1 = [row["top1_active_recall_pct"] for row in levels]
    topk = [row["topk_active_recall_pct"] for row in levels]
    allow = [row["gate_grounded_allow_pct"] for row in levels]

    fig, ax = plt.subplots(figsize=(8.6, 4.6), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    ax.plot(xs, topk, marker="^", linewidth=2.2, color="#7C3AED", label="Top-3 Active Recall (%)")
    ax.plot(xs, allow, marker="s", linewidth=2.4, color="#059669", label="Gate Grounded Allow (%)")
    ax.plot(xs, top1, marker="o", linewidth=2.4, color="#DC2626", label="Top-1 Active Recall (%)")

    ax.set_xlabel("Injected Near-Duplicate Numeric Distractor Chunks (count)")
    ax.set_ylabel("Rate (%)")
    ax.set_ylim(45, 108)
    ax.set_xticks(xs)
    ax.set_title(
        "Exp 3: Near-Duplicate Distractor Sensitivity (14 Grounded Active Cases, top_k=3)",
        fontsize=11,
        fontweight="bold",
    )
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend(loc="lower left", frameon=True)
    fig.tight_layout()

    out = CHARTS_DIR / "exp3_distractor_sensitivity.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main() -> int:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [render_exp1_chart(), render_exp2_chart(), render_exp3_chart()]
    for path in outputs:
        print(f"Rendered {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
