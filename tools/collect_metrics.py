"""Collect machine-measured metrics from junit.xml, coverage.json, and experiments."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP_DIR = ROOT / "docs" / "experiments"
METRICS_PATH = ROOT / "docs" / "metrics.json"


def _read_junit_total(path: Path) -> int:
    tree = ET.parse(str(path))
    root = tree.getroot()
    return int(root.attrib.get("tests", 0))


def _read_coverage_pct(path: Path) -> float:
    data = json.loads(path.read_text(encoding="utf-8"))
    return float(data["line_coverage_pct"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args(argv)

    if not args.skip_tests:
        subprocess.check_call([sys.executable, "tools/run_tests.py"], cwd=str(ROOT))
    subprocess.check_call([sys.executable, "experiments/run_all.py"], cwd=str(ROOT))

    tests_total = _read_junit_total(ROOT / "junit.xml")
    cov_pct = _read_coverage_pct(ROOT / "coverage.json")

    exp1 = json.loads((EXP_DIR / "exp1_crosswalk_blind_spot.json").read_text(encoding="utf-8"))
    exp2 = json.loads((EXP_DIR / "exp2_dedup_tradeoff.json").read_text(encoding="utf-8"))
    exp3 = json.loads((EXP_DIR / "exp3_blast_radius_propagation.json").read_text(encoding="utf-8"))
    exp4 = json.loads(
        (EXP_DIR / "exp4_staleness_and_boundary_sensitivity.json").read_text(encoding="utf-8")
    )

    metrics = {
        "tests_total": tests_total,
        "coverage_line_pct": cov_pct,
        "total_families": exp1["total_families"],
        "total_clauses": exp1["total_clauses"],
        "naive_passing_clauses": exp1["naive_passing_clauses"],
        "true_passing_clauses": exp1["true_passing_clauses"],
        "false_assurance_clauses": exp1["false_assurance_clauses"],
        "false_assurance_rate_pct": exp1["false_assurance_rate_pct"],
        "false_assurance_relaxed_scope": exp1["false_assurance_relaxed_scope"],
        "predicate_only_silent_failures": exp1["predicate_only_silent_failures"],
        "scope_shortcut_silent_failures": exp1["scope_shortcut_silent_failures"],
        "stale_evidence_clauses": exp1["stale_evidence_clauses"],
        "scope_mismatch_clauses": exp1["scope_mismatch_clauses"],
        "resolution_floor_pct": exp1["resolution_floor_pct"],
        "hours_unrationalized": exp2["hours_unrationalized"],
        "hours_safe_dedup": exp2["hours_safe_dedup"],
        "hours_saved_safe": exp2["hours_saved_safe"],
        "hours_saved_safe_pct": exp2["hours_saved_safe_pct"],
        "naive_dedup_unsafe_merges": exp2["naive_dedup_unsafe_merges"],
        "critical_blast_radius_families": exp3["critical_blast_radius_families"],
        "strict_30d_true_pass": exp4["strict_30d_true_pass"],
        "permissive_180d_true_pass": exp4["permissive_180d_true_pass"],
    }

    anchors = {
        "tests_total": ["{} tests"],
        "coverage_line_pct": ["{}% line coverage", "{}%"],
        "total_families": ["{} control families", "{} families"],
        "total_clauses": ["{} framework clauses", "{} clauses"],
        "naive_passing_clauses": ["{}/98 naive", "{} naive passes"],
        "true_passing_clauses": ["{}/98 true", "{} true passes"],
        "false_assurance_clauses": ["{} silent failures", "{} clauses silently fail"],
        "false_assurance_rate_pct": ["{}% of naive passes", "{}%"],
        "predicate_only_silent_failures": ["{} predicate-only"],
        "scope_shortcut_silent_failures": ["{} scope-shortcut"],
        "stale_evidence_clauses": ["{} stale evidence", "{} stale clauses"],
        "resolution_floor_pct": ["{}% resolution floor", "1/93 ({}%)"],
        "hours_unrationalized": ["{}h unrationalized", "{}h"],
        "hours_safe_dedup": ["{}h safe", "{}h"],
        "hours_saved_safe": ["saves {}h", "{}h saved"],
        "hours_saved_safe_pct": ["{}% reduction", "{}%"],
        "naive_dedup_unsafe_merges": ["{} unsafe merges"],
        "critical_blast_radius_families": ["{} critical families", "{} families impact"],
        "strict_30d_true_pass": ["{} true passes at 30d", "{} at 30d"],
        "permissive_180d_true_pass": ["{} true passes at 180d", "{} at 180d"],
    }

    checked_docs = [
        "README.md",
        "CHANGELOG.md",
        "docs/adr/ADR-001-evidence-predicate-model-over-crosswalk-labels.md",
        "docs/adr/ADR-002-sqlite-and-stdlib-over-graph-database.md",
        "docs/adr/ADR-003-offline-grc-adapter-contract.md",
        "docs/adr/ADR-004-conservative-deduplication-and-opt-in-strict-ci.md",
        "docs/adr/ADR-005-measurement-boundary-and-fixture-limits.md",
    ]

    payload = {
        "metrics": metrics,
        "anchors": anchors,
        "checked_documents": checked_docs,
        "note": "Every value is produced by running the test suite and deterministic experiments.",
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {METRICS_PATH.relative_to(ROOT)} with {len(metrics)} metrics.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
