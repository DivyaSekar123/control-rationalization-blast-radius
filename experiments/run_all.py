"""Run all four deterministic experiments and emit JSON to docs/experiments/."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from control_blast_radius.adapter import (  # noqa: E402
    load_crosswalk_bundle,
    load_evidence_bundle,
)
from control_blast_radius.config import load_policy  # noqa: E402
from control_blast_radius.engine import evaluate_corpus  # noqa: E402

EXP_DIR = ROOT / "docs" / "experiments"


def _write(name: str, payload: dict) -> None:
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    target = EXP_DIR / name
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def run_all() -> dict[str, dict]:
    policy = load_policy(ROOT / "configs" / "policy.json")
    families, clauses = load_crosswalk_bundle(ROOT / "data" / "controls_crosswalk.json")
    evidence = load_evidence_bundle(ROOT / "data" / "evidence_bundle.json")

    baseline = evaluate_corpus(families, clauses, evidence, policy)
    relaxed_scope_policy = replace(policy, require_exact_scope_match=False)
    relaxed_scope = evaluate_corpus(families, clauses, evidence, relaxed_scope_policy)

    # Experiment 1: Naive crosswalk blind spot breakdown
    pred_only_fails = sum(
        1
        for ev in baseline.evaluations
        if ev.false_assurance and not ev.scope_mismatch and not ev.stale_evidence
    )
    scope_only_fails = sum(
        1 for ev in baseline.evaluations if ev.false_assurance and ev.scope_mismatch
    )
    resolution_floor_pct = round(100.0 / baseline.naive_passing_clauses, 2)
    exp1 = {
        "experiment": "exp1_crosswalk_blind_spot",
        "total_families": baseline.total_families,
        "total_clauses": baseline.total_clauses,
        "naive_passing_clauses": baseline.naive_passing_clauses,
        "true_passing_clauses": baseline.true_passing_clauses,
        "false_assurance_clauses": baseline.false_assurance_clauses,
        "false_assurance_rate_pct": baseline.false_assurance_rate_pct,
        "false_assurance_relaxed_scope": relaxed_scope.false_assurance_clauses,
        "false_assurance_rate_relaxed_scope_pct": relaxed_scope.false_assurance_rate_pct,
        "predicate_only_silent_failures": pred_only_fails,
        "scope_shortcut_silent_failures": scope_only_fails,
        "stale_evidence_clauses": baseline.stale_evidence_clauses,
        "scope_mismatch_clauses": baseline.scope_mismatch_clauses,
        "resolution_floor_pct": resolution_floor_pct,
        "framework_summary": baseline.framework_summary,
    }
    _write("exp1_crosswalk_blind_spot.json", exp1)

    # Experiment 2: Deduplication hours saved vs unsafe merge risk
    exp2 = {
        "experiment": "exp2_dedup_tradeoff",
        "unrationalized_tests": baseline.total_clauses,
        "safe_dedup_tests": len(baseline.dedup_groups),
        "naive_dedup_tests": baseline.total_families,
        "hours_unrationalized": baseline.hours_unrationalized,
        "hours_safe_dedup": baseline.hours_safe_dedup,
        "hours_naive_dedup": baseline.hours_naive_dedup,
        "hours_saved_safe": baseline.hours_saved_safe,
        "hours_saved_safe_pct": round(
            100.0 * baseline.hours_saved_safe / baseline.hours_unrationalized, 2
        ),
        "naive_dedup_unsafe_merges": baseline.naive_dedup_unsafe_merges,
        "naive_dedup_false_assurance_cost": baseline.false_assurance_clauses,
    }
    _write("exp2_dedup_tradeoff.json", exp2)

    # Experiment 3: Blast-radius propagation ranking
    critical_list = [
        {
            "family_id": entry.family_id,
            "domain": entry.domain,
            "criticality": entry.criticality,
            "mapped_frameworks": entry.mapped_frameworks,
            "impacted_frameworks": entry.impacted_frameworks,
            "silent_failures": entry.silent_failures,
            "has_stale_evidence": entry.has_stale_evidence,
            "affected_framework_names": list(entry.affected_framework_names),
        }
        for entry in baseline.blast_radius
        if entry.impacted_frameworks >= policy.critical_blast_radius_frameworks
    ]
    exp3 = {
        "experiment": "exp3_blast_radius_propagation",
        "critical_threshold_frameworks": policy.critical_blast_radius_frameworks,
        "critical_blast_radius_families": len(critical_list),
        "max_impacted_frameworks": baseline.blast_radius[0].impacted_frameworks,
        "top_family_id": baseline.blast_radius[0].family_id,
        "critical_families": critical_list,
    }
    _write("exp3_blast_radius_propagation.json", exp3)

    # Experiment 4: Evidence staleness sensitivity sweep
    sweep_rows = []
    for age_limit in (30, 60, 90, 120, 180):
        res = evaluate_corpus(
            families,
            clauses,
            evidence,
            policy,
            max_evidence_age_override=age_limit,
        )
        sweep_rows.append(
            {
                "max_evidence_age_days": age_limit,
                "naive_passing_clauses": res.naive_passing_clauses,
                "true_passing_clauses": res.true_passing_clauses,
                "stale_evidence_clauses": res.stale_evidence_clauses,
                "false_assurance_clauses": res.false_assurance_clauses,
                "false_assurance_rate_pct": res.false_assurance_rate_pct,
            }
        )
    exp4 = {
        "experiment": "exp4_staleness_and_boundary_sensitivity",
        "sweep": sweep_rows,
        "strict_30d_true_pass": sweep_rows[0]["true_passing_clauses"],
        "permissive_180d_true_pass": sweep_rows[-1]["true_passing_clauses"],
    }
    _write("exp4_staleness_and_boundary_sensitivity.json", exp4)

    return {"exp1": exp1, "exp2": exp2, "exp3": exp3, "exp4": exp4}


def main() -> int:
    results = run_all()
    e1 = results["exp1"]
    e2 = results["exp2"]
    e3 = results["exp3"]
    e4 = results["exp4"]
    print("Experiment Summary")
    print("-" * 72)
    print(
        f"exp1: {e1['false_assurance_clauses']}/{e1['naive_passing_clauses']} "
        f"naive passes silently fail ({e1['false_assurance_rate_pct']}%)"
    )
    print(
        f"exp2: safe dedup saves {e2['hours_saved_safe']}h "
        f"({e2['hours_saved_safe_pct']}%), avoids {e2['naive_dedup_unsafe_merges']} unsafe merges"
    )
    print(
        f"exp3: {e3['critical_blast_radius_families']} critical families "
        f"(top: {e3['top_family_id']} impacts {e3['max_impacted_frameworks']} frameworks)"
    )
    print(
        f"exp4: true passes move from {e4['strict_30d_true_pass']} (30d max age) "
        f"to {e4['permissive_180d_true_pass']} (180d max age)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
