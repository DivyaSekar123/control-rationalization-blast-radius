"""Offline GRC wire adapter contract for crosswalk and evidence bundles.

Normalizes exported JSON payloads from GRC tools or OSCAL-like documents into
internal typed dataclasses with strict schema validation and zero network calls.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from control_blast_radius.models import (
    AuditReport,
    ControlFamily,
    EvidenceArtifact,
    FrameworkClause,
    ValidationError,
)


def _require_keys(obj: dict[str, Any], required: tuple[str, ...], label: str) -> None:
    missing = [key for key in required if key not in obj]
    if missing:
        raise ValidationError(f"{label} missing required fields: {', '.join(missing)}")


def load_crosswalk_bundle(
    path: str | Path,
) -> tuple[list[ControlFamily], list[FrameworkClause]]:
    """Load and validate a crosswalk JSON bundle into typed domain objects."""

    bundle_path = Path(path)
    if not bundle_path.is_file():
        raise ValidationError(f"Crosswalk file not found: {bundle_path}")
    try:
        raw = json.loads(bundle_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in crosswalk {bundle_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValidationError("Crosswalk bundle must be a JSON object.")
    _require_keys(raw, ("schema_version", "families", "clauses"), "Crosswalk bundle")

    families: list[ControlFamily] = []
    for item in raw["families"]:
        _require_keys(
            item,
            (
                "family_id",
                "domain",
                "title",
                "parent_framework",
                "parent_control_id",
                "evidence_domain",
                "criticality",
            ),
            "Control family",
        )
        families.append(
            ControlFamily(
                family_id=str(item["family_id"]),
                domain=str(item["domain"]),
                title=str(item["title"]),
                parent_framework=str(item["parent_framework"]),
                parent_control_id=str(item["parent_control_id"]),
                evidence_domain=str(item["evidence_domain"]),
                criticality=str(item["criticality"]),
            )
        )

    clauses: list[FrameworkClause] = []
    for item in raw["clauses"]:
        _require_keys(
            item,
            (
                "clause_id",
                "family_id",
                "framework",
                "control_ref",
                "title",
                "scope_tag",
                "predicate_key",
                "operator",
                "threshold",
                "is_baseline",
                "rationale",
            ),
            "Framework clause",
        )
        clauses.append(
            FrameworkClause(
                clause_id=str(item["clause_id"]),
                family_id=str(item["family_id"]),
                framework=str(item["framework"]),
                control_ref=str(item["control_ref"]),
                title=str(item["title"]),
                scope_tag=str(item["scope_tag"]),
                predicate_key=str(item["predicate_key"]),
                operator=str(item["operator"]),
                threshold=item["threshold"],
                is_baseline=bool(item["is_baseline"]),
                rationale=str(item["rationale"]),
            )
        )

    return families, clauses


def load_evidence_bundle(path: str | Path) -> list[EvidenceArtifact]:
    """Load and validate an evidence JSON bundle into typed artifacts."""

    bundle_path = Path(path)
    if not bundle_path.is_file():
        raise ValidationError(f"Evidence file not found: {bundle_path}")
    try:
        raw = json.loads(bundle_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in evidence {bundle_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValidationError("Evidence bundle must be a JSON object.")
    _require_keys(raw, ("schema_version", "artifacts"), "Evidence bundle")

    artifacts: list[EvidenceArtifact] = []
    for item in raw["artifacts"]:
        _require_keys(
            item,
            (
                "evidence_id",
                "family_id",
                "evidence_domain",
                "scope_tag",
                "age_days",
                "max_age_days",
                "attributes",
                "source_system",
                "owner_team",
            ),
            "Evidence artifact",
        )
        if not isinstance(item["attributes"], dict):
            raise ValidationError(
                f"Evidence artifact '{item['evidence_id']}' attributes must be an object."
            )
        artifacts.append(
            EvidenceArtifact(
                evidence_id=str(item["evidence_id"]),
                family_id=str(item["family_id"]),
                evidence_domain=str(item["evidence_domain"]),
                scope_tag=str(item["scope_tag"]),
                age_days=int(item["age_days"]),
                max_age_days=int(item["max_age_days"]),
                attributes=dict(item["attributes"]),
                source_system=str(item["source_system"]),
                owner_team=str(item["owner_team"]),
            )
        )
    return artifacts


def report_to_dict(report: AuditReport) -> dict[str, Any]:
    """Serialize an AuditReport into a deterministic JSON-ready wire payload."""

    return {
        "policy_version": report.policy_version,
        "summary": {
            "total_families": report.total_families,
            "total_clauses": report.total_clauses,
            "naive_passing_clauses": report.naive_passing_clauses,
            "true_passing_clauses": report.true_passing_clauses,
            "false_assurance_clauses": report.false_assurance_clauses,
            "false_assurance_rate_pct": report.false_assurance_rate_pct,
            "stale_evidence_clauses": report.stale_evidence_clauses,
            "scope_mismatch_clauses": report.scope_mismatch_clauses,
            "critical_blast_radius_families": report.critical_blast_radius_families,
            "hours_unrationalized": report.hours_unrationalized,
            "hours_naive_dedup": report.hours_naive_dedup,
            "hours_safe_dedup": report.hours_safe_dedup,
            "hours_saved_safe": report.hours_saved_safe,
            "naive_dedup_unsafe_merges": report.naive_dedup_unsafe_merges,
        },
        "framework_summary": report.framework_summary,
        "blast_radius": [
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
            for entry in report.blast_radius
        ],
        "dedup_groups": [
            {
                "family_id": grp.family_id,
                "predicate_key": grp.predicate_key,
                "scope_tag": grp.scope_tag,
                "governing_clause_id": grp.governing_clause_id,
                "governing_framework": grp.governing_framework,
                "governing_operator": grp.governing_operator,
                "governing_threshold": grp.governing_threshold,
                "covered_clause_ids": list(grp.covered_clause_ids),
                "merged_count": grp.merged_count,
            }
            for grp in report.dedup_groups
        ],
        "evaluations": [
            {
                "clause_id": ev.clause_id,
                "family_id": ev.family_id,
                "framework": ev.framework,
                "control_ref": ev.control_ref,
                "parent_status": ev.parent_status,
                "actual_status": ev.actual_status,
                "false_assurance": ev.false_assurance,
                "stale_evidence": ev.stale_evidence,
                "scope_mismatch": ev.scope_mismatch,
                "gap_summary": ev.gap_summary,
            }
            for ev in report.evaluations
        ],
    }
