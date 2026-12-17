"""Command-line interface with diagnostic comparison tables and explicit exit codes.

Exit codes:
  0: evaluation completed cleanly (or false assurance within policy threshold).
  1: strict policy violation detected (false assurance exceeds threshold).
  2: invalid input, missing file, or contract validation error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from control_blast_radius.adapter import (
    load_crosswalk_bundle,
    load_evidence_bundle,
    report_to_dict,
)
from control_blast_radius.config import load_policy
from control_blast_radius.engine import evaluate_corpus
from control_blast_radius.fixtures import write_fixture_files
from control_blast_radius.models import AuditReport, ValidationError
from control_blast_radius.store import write_audit_database


def format_comparison_table(report: AuditReport) -> str:
    """Render a scannable comparison between naive crosswalks and evidence evaluation."""

    lines = [
        "Control Rationalization Blast-Radius Comparison",
        "=" * 78,
        f"Families: {report.total_families} | Clauses: {report.total_clauses} | "
        f"Policy: v{report.policy_version}",
        f"Naive Parent PASS: {report.naive_passing_clauses}/{report.total_clauses} | "
        f"True Evidence PASS: {report.true_passing_clauses}/{report.total_clauses}",
        f"Silent False Assurance: {report.false_assurance_clauses} clauses "
        f"({report.false_assurance_rate_pct:.2f}% of naive passes)",
        f"Stale Evidence Clauses: {report.stale_evidence_clauses} | "
        f"Scope Mismatch Clauses: {report.scope_mismatch_clauses}",
        f"Critical Blast-Radius Families (>=3 fw impacted): "
        f"{report.critical_blast_radius_families}",
        f"Audit Hours: Unrationalized {report.hours_unrationalized:.1f}h | "
        f"Safe Dedup {report.hours_safe_dedup:.1f}h "
        f"(saves {report.hours_saved_safe:.1f}h) | "
        f"Naive Unsafe Merges: {report.naive_dedup_unsafe_merges}",
        "-" * 78,
        f"{'Framework':<16} {'Clauses':>7} {'NaivePass':>9} {'TruePass':>8} "
        f"{'SilentFail':>10} {'FARate%':>8}",
        "-" * 78,
    ]
    for fw, st in report.framework_summary.items():
        lines.append(
            f"{fw:<16} {st['total_clauses']:>7} {st['naive_passing_clauses']:>9} "
            f"{st['true_passing_clauses']:>8} {st['false_assurance_clauses']:>10} "
            f"{st['false_assurance_rate_pct']:>7.2f}%"
        )
    lines.append("-" * 78)
    lines.append("Top Blast-Radius Families:")
    for entry in report.blast_radius[:5]:
        affected = ", ".join(entry.affected_framework_names) or "none"
        lines.append(
            f"  {entry.family_id} ({entry.domain}): "
            f"{entry.impacted_frameworks}/{entry.mapped_frameworks} impacted "
            f"[{entry.silent_failures} silent] -> {affected}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""

    parser = argparse.ArgumentParser(
        prog="control-blast-radius",
        description="Evidence-aware multi-framework control rationalization analyzer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    seed = sub.add_parser("seed", help="Generate deterministic JSON fixture bundles.")
    seed.add_argument("--data-dir", default="data", help="Output directory for fixtures.")

    audit = sub.add_parser("audit", help="Evaluate crosswalk against observed evidence.")
    audit.add_argument("--policy", default="configs/policy.json", help="Policy JSON path.")
    audit.add_argument(
        "--crosswalk", default="data/controls_crosswalk.json", help="Crosswalk bundle path."
    )
    audit.add_argument(
        "--evidence", default="data/evidence_bundle.json", help="Evidence bundle path."
    )
    audit.add_argument(
        "--format", choices=("table", "json"), default="table", help="Output format."
    )
    audit.add_argument(
        "--compare", action="store_true", help="Print naive vs evidence comparison table."
    )
    audit.add_argument(
        "--strict", action="store_true", help="Exit 1 when false assurance exceeds policy."
    )
    audit.add_argument("--export-db", default=None, help="Optional SQLite DB output path.")
    audit.add_argument(
        "--schema", default="data/framework_schema.sql", help="SQLite schema SQL path."
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run CLI command and return process exit code."""

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "seed":
            cw_path, ev_path = write_fixture_files(args.data_dir)
            print(f"Wrote fixtures: {cw_path}, {ev_path}")
            return 0

        policy = load_policy(args.policy)
        families, clauses = load_crosswalk_bundle(args.crosswalk)
        evidence = load_evidence_bundle(args.evidence)
        report = evaluate_corpus(families, clauses, evidence, policy)

        if args.export_db:
            db_path = write_audit_database(
                args.export_db, args.schema, families, clauses, evidence, report
            )
            print(f"Exported SQLite audit database: {db_path}", file=sys.stderr)

        if args.format == "json":
            print(json.dumps(report_to_dict(report), indent=2))
        else:
            print(format_comparison_table(report))

        strict_enabled = args.strict or policy.strict_mode
        if strict_enabled and (
            report.false_assurance_rate_pct > policy.max_acceptable_false_assurance_pct
        ):
            return 1
        return 0
    except ValidationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
