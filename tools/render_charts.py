"""Render data-driven matplotlib PNG charts directly from docs/experiments/*.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXP_DIR = ROOT / "docs" / "experiments"
CHART_DIR = ROOT / "docs" / "charts"


def _render_framework_chart() -> Path:
    exp1 = json.loads((EXP_DIR / "exp1_crosswalk_blind_spot.json").read_text(encoding="utf-8"))
    summary = exp1["framework_summary"]
    frameworks = list(summary.keys())
    naive_pass = [summary[fw]["naive_passing_clauses"] for fw in frameworks]
    true_pass = [summary[fw]["true_passing_clauses"] for fw in frameworks]
    silent_fail = [summary[fw]["false_assurance_clauses"] for fw in frameworks]

    x = list(range(len(frameworks)))
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
    ax.bar(x, true_pass, label="True evidence PASS", color="#16a34a", width=0.62)
    ax.bar(
        x,
        silent_fail,
        bottom=true_pass,
        label="Silent false assurance (parent PASS, child FAIL)",
        color="#dc2626",
        width=0.62,
    )
    ax.set_xticks(x)
    ax.set_xticklabels([fw.replace("_", "\n") for fw in frameworks], fontsize=9)
    ax.set_ylabel("Number of clauses (count)")
    ax.set_title(
        "Naive Crosswalk Passes vs. Evidence-Evaluated Passes by Framework\n"
        "(98 clauses across 18 control families, policy v1.0.0)"
    )
    for idx, (tp, sf, np) in enumerate(zip(true_pass, silent_fail, naive_pass)):
        if sf > 0:
            ax.text(
                idx,
                np + 0.35,
                f"{sf} silent",
                ha="center",
                va="bottom",
                fontsize=8,
                color="#991b1b",
                fontweight="bold",
            )
    ax.set_ylim(0, max(naive_pass) + 3.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    out = CHART_DIR / "framework_false_assurance.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def _render_dedup_tradeoff_chart() -> Path:
    exp2 = json.loads((EXP_DIR / "exp2_dedup_tradeoff.json").read_text(encoding="utf-8"))
    labels = ["Unrationalized\n(98 tests)", "Safe Dedup\n(63 tests)", "Naive Dedup\n(18 tests)"]
    hours = [
        exp2["hours_unrationalized"],
        exp2["hours_safe_dedup"],
        exp2["hours_naive_dedup"],
    ]
    false_assurance = [0, 0, exp2["naive_dedup_false_assurance_cost"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6), dpi=160)
    colors = ["#475569", "#0284c7", "#dc2626"]
    bars = ax1.bar(labels, hours, color=colors, width=0.58)
    ax1.set_ylabel("Estimated audit hours (hours)")
    ax1.set_title("Audit Effort by Rationalization Strategy")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars, hours):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val + 14,
            f"{val:.1f}h",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )
    ax1.set_ylim(0, max(hours) + 90)

    bars2 = ax2.bar(labels, false_assurance, color=colors, width=0.58)
    ax2.set_ylabel("Silent false assurance (clauses)")
    ax2.set_title("Silent Compliance Failures Introduced")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars2, false_assurance):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.8,
            f"{val}",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )
    ax2.set_ylim(0, max(false_assurance) + 7)
    fig.suptitle(
        "Cost vs. Assurance Trade-Off: Safe Predicate-Aware Deduplication Saves 227.5h "
        "Without Dropping Stricter Clauses",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out = CHART_DIR / "dedup_vs_risk_tradeoff.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def main() -> int:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    p1 = _render_framework_chart()
    p2 = _render_dedup_tradeoff_chart()
    print(f"Generated charts: {p1.relative_to(ROOT)}, {p2.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
