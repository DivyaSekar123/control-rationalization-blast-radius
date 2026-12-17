"""Core evidence-predicate evaluator, deduplication planner, and blast-radius engine.

Implements the structural asymmetry check that label-only crosswalks cannot perform:
a passing parent control does not imply passing child clauses when child predicates
impose tighter numeric bounds, stricter scopes, or fresher evidence requirements.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from control_blast_radius.config import PolicyConfig
from control_blast_radius.models import (
    AuditReport,
    BlastRadiusEntry,
    ClauseEvaluation,
    ControlFamily,
    DeduplicationGroup,
    EvidenceArtifact,
    FrameworkClause,
    ValidationError,
)

SUPPORTED_OPERATORS = (">=", "<=", "==")


def evaluate_predicate(operator: str, observed: Any, threshold: Any) -> bool:
    """Evaluate one typed control predicate with explicit operator polarity."""

    if operator not in SUPPORTED_OPERATORS:
        raise ValidationError(f"Unsupported operator: {operator!r}")
    if operator == "==":
        return bool(observed == threshold)
    if isinstance(observed, bool) or isinstance(threshold, bool):
        raise ValidationError(
            f"Ordering operator {operator!r} cannot compare boolean values."
        )
    if not isinstance(observed, (int, float)) or not isinstance(threshold, (int, float)):
        raise ValidationError(
            f"Ordering operator {operator!r} requires numeric values, got "
            f"{type(observed).__name__} and {type(threshold).__name__}."
        )
    if operator == ">=":
        return float(observed) >= float(threshold)
    return float(observed) <= float(threshold)


def is_stricter_or_equal(clause_a: FrameworkClause, clause_b: FrameworkClause) -> bool:
    """Return True when satisfying clause_a mathematically guarantees clause_b."""

    if clause_a.predicate_key != clause_b.predicate_key:
        return False
    if clause_a.operator != clause_b.operator:
        return False
    if clause_a.operator == "==":
        return bool(clause_a.threshold == clause_b.threshold)
    if clause_a.operator == ">=":
        return float(clause_a.threshold) >= float(clause_b.threshold)
    return float(clause_a.threshold) <= float(clause_b.threshold)


def _select_evidence(
    clause: FrameworkClause,
    evidence_by_family: dict[str, list[EvidenceArtifact]],
) -> tuple[EvidenceArtifact | None, bool]:
    """Select exact-scope evidence when present; otherwise return fallback + mismatch flag."""

    candidates = evidence_by_family.get(clause.family_id, [])
    if not candidates:
        return None, False
    for artifact in candidates:
        if artifact.scope_tag == clause.scope_tag:
            return artifact, False
    return candidates[0], True


def plan_deduplication(
    clauses: list[FrameworkClause],
    policy: PolicyConfig,
) -> tuple[list[DeduplicationGroup], int]:
    """Group clauses safely under the strictest governing predicate.

    Also counts how many unsafe merges a naive family-level crosswalk would perform
    by assuming all clauses in the same family share one parent test.
    """

    by_family: dict[str, list[FrameworkClause]] = defaultdict(list)
    for clause in clauses:
        by_family[clause.family_id].append(clause)

    unsafe_merges = 0
    for family_clauses in by_family.values():
        if len(family_clauses) <= 1:
            continue
        unique_signatures = {
            (c.predicate_key, c.operator, repr(c.threshold), c.scope_tag)
            for c in family_clauses
        }
        if len(unique_signatures) > 1:
            unsafe_merges += len(unique_signatures) - 1

    grouped: dict[tuple[str, str, str, str], list[FrameworkClause]] = defaultdict(list)
    for clause in clauses:
        scope_key = clause.scope_tag if policy.require_exact_scope_match else "ANY"
        grouped[(clause.family_id, clause.predicate_key, clause.operator, scope_key)].append(
            clause
        )

    dedup_groups: list[DeduplicationGroup] = []
    for (family_id, pred_key, op, scope_key), members in sorted(grouped.items()):
        if op == ">=":
            governing = max(members, key=lambda c: float(c.threshold))
        elif op == "<=":
            governing = min(members, key=lambda c: float(c.threshold))
        else:
            governing = sorted(members, key=lambda c: (not c.is_baseline, c.clause_id))[0]
            # Equality clauses with conflicting target booleans/strings cannot merge.
            distinct_vals = {repr(m.threshold) for m in members}
            if len(distinct_vals) > 1:
                for member in sorted(members, key=lambda c: c.clause_id):
                    dedup_groups.append(
                        DeduplicationGroup(
                            family_id=family_id,
                            predicate_key=pred_key,
                            scope_tag=scope_key,
                            governing_clause_id=member.clause_id,
                            governing_framework=member.framework,
                            governing_operator=member.operator,
                            governing_threshold=member.threshold,
                            covered_clause_ids=(member.clause_id,),
                            merged_count=1,
                        )
                    )
                continue

        dedup_groups.append(
            DeduplicationGroup(
                family_id=family_id,
                predicate_key=pred_key,
                scope_tag=scope_key,
                governing_clause_id=governing.clause_id,
                governing_framework=governing.framework,
                governing_operator=governing.operator,
                governing_threshold=governing.threshold,
                covered_clause_ids=tuple(sorted(m.clause_id for m in members)),
                merged_count=len(members),
            )
        )

    return dedup_groups, unsafe_merges


def evaluate_corpus(
    families: list[ControlFamily],
    clauses: list[FrameworkClause],
    evidence: list[EvidenceArtifact],
    policy: PolicyConfig,
    *,
    max_evidence_age_override: int | None = None,
) -> AuditReport:
    """Evaluate all framework clauses against observed evidence and compute blast radius."""

    if not families:
        raise ValidationError("Control families list cannot be empty.")
    if not clauses:
        raise ValidationError("Framework clauses list cannot be empty.")

    family_map = {f.family_id: f for f in families}
    evidence_by_family: dict[str, list[EvidenceArtifact]] = defaultdict(list)
    for artifact in evidence:
        evidence_by_family[artifact.family_id].append(artifact)

    # First pass: compute parent baseline status for every control family.
    baseline_status: dict[str, str] = {}
    for clause in clauses:
        if clause.is_baseline:
            artifact, scope_mismatch = _select_evidence(clause, evidence_by_family)
            if artifact is None or scope_mismatch:
                baseline_status[clause.family_id] = "FAIL"
                continue
            max_age = (
                max_evidence_age_override
                if max_evidence_age_override is not None
                else min(artifact.max_age_days, policy.default_max_evidence_age_days)
            )
            stale = artifact.age_days > max_age
            observed = artifact.attributes.get(clause.predicate_key)
            if stale or observed is None:
                baseline_status[clause.family_id] = "FAIL"
            else:
                passed = evaluate_predicate(clause.operator, observed, clause.threshold)
                baseline_status[clause.family_id] = "PASS" if passed else "FAIL"

    evaluations: list[ClauseEvaluation] = []
    fw_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "total_clauses": 0,
            "naive_passing_clauses": 0,
            "true_passing_clauses": 0,
            "false_assurance_clauses": 0,
            "stale_evidence_clauses": 0,
            "scope_mismatch_clauses": 0,
        }
    )
    family_frameworks: dict[str, set[str]] = defaultdict(set)
    family_failed_frameworks: dict[str, set[str]] = defaultdict(set)
    family_silent_failures: dict[str, int] = defaultdict(int)
    family_stale: dict[str, bool] = defaultdict(bool)

    for clause in sorted(clauses, key=lambda c: (c.family_id, c.framework, c.clause_id)):
        if clause.family_id not in family_map:
            raise ValidationError(
                f"Clause '{clause.clause_id}' references unknown family '{clause.family_id}'."
            )
        parent_st = baseline_status.get(clause.family_id, "FAIL")
        artifact, scope_mismatch = _select_evidence(clause, evidence_by_family)
        family_frameworks[clause.family_id].add(clause.framework)

        stale = False
        actual_st = "FAIL"
        gap_parts: list[str] = []

        if artifact is None:
            gap_parts.append("no evidence artifact linked")
        else:
            max_age = (
                max_evidence_age_override
                if max_evidence_age_override is not None
                else min(artifact.max_age_days, policy.default_max_evidence_age_days)
            )
            stale = artifact.age_days > max_age
            if stale:
                gap_parts.append(f"evidence stale ({artifact.age_days}d > {max_age}d)")
            if scope_mismatch and policy.require_exact_scope_match:
                gap_parts.append(
                    f"scope mismatch (expected {clause.scope_tag}, got {artifact.scope_tag})"
                )
            observed = artifact.attributes.get(clause.predicate_key)
            if observed is None:
                gap_parts.append(f"missing attribute '{clause.predicate_key}'")
            else:
                predicate_ok = evaluate_predicate(clause.operator, observed, clause.threshold)
                if not predicate_ok:
                    gap_parts.append(
                        f"{clause.predicate_key}={observed} fails "
                        f"{clause.operator} {clause.threshold}"
                    )
                if (
                    predicate_ok
                    and not stale
                    and not (scope_mismatch and policy.require_exact_scope_match)
                ):
                    actual_st = "PASS"

        false_assurance = parent_st == "PASS" and actual_st == "FAIL"
        gap_summary = "; ".join(gap_parts) if gap_parts else "meets predicate and freshness bounds"

        evaluations.append(
            ClauseEvaluation(
                clause_id=clause.clause_id,
                family_id=clause.family_id,
                framework=clause.framework,
                control_ref=clause.control_ref,
                parent_status=parent_st,
                actual_status=actual_st,
                false_assurance=false_assurance,
                stale_evidence=stale,
                scope_mismatch=scope_mismatch,
                gap_summary=gap_summary,
            )
        )

        st = fw_stats[clause.framework]
        st["total_clauses"] += 1
        if parent_st == "PASS":
            st["naive_passing_clauses"] += 1
        if actual_st == "PASS":
            st["true_passing_clauses"] += 1
        if false_assurance:
            st["false_assurance_clauses"] += 1
            family_silent_failures[clause.family_id] += 1
        if stale:
            st["stale_evidence_clauses"] += 1
            family_stale[clause.family_id] = True
        if scope_mismatch:
            st["scope_mismatch_clauses"] += 1
        if actual_st == "FAIL":
            family_failed_frameworks[clause.family_id].add(clause.framework)

    for fw, st in fw_stats.items():
        naive_pass = st["naive_passing_clauses"]
        st["false_assurance_rate_pct"] = (
            round(100.0 * st["false_assurance_clauses"] / naive_pass, 2)
            if naive_pass > 0
            else 0.0
        )

    blast_radius_entries: list[BlastRadiusEntry] = []
    for family_id, fam in sorted(family_map.items()):
        impacted = sorted(family_failed_frameworks[family_id])
        blast_radius_entries.append(
            BlastRadiusEntry(
                family_id=family_id,
                domain=fam.domain,
                criticality=fam.criticality,
                mapped_frameworks=len(family_frameworks[family_id]),
                impacted_frameworks=len(impacted),
                silent_failures=family_silent_failures[family_id],
                has_stale_evidence=family_stale[family_id],
                affected_framework_names=tuple(impacted),
            )
        )
    blast_radius_entries.sort(
        key=lambda e: (-e.impacted_frameworks, -e.silent_failures, e.family_id)
    )

    dedup_groups, unsafe_merges = plan_deduplication(clauses, policy)
    hours_per_unit = policy.hours_per_control_test + policy.hours_per_evidence_collection
    hours_unrationalized = round(len(clauses) * hours_per_unit, 1)
    hours_naive_dedup = round(len(families) * hours_per_unit, 1)
    hours_safe_dedup = round(len(dedup_groups) * hours_per_unit, 1)
    hours_saved_safe = round(hours_unrationalized - hours_safe_dedup, 1)

    naive_passing_total = sum(1 for e in evaluations if e.parent_status == "PASS")
    true_passing_total = sum(1 for e in evaluations if e.actual_status == "PASS")
    false_assurance_total = sum(1 for e in evaluations if e.false_assurance)
    stale_total = sum(1 for e in evaluations if e.stale_evidence)
    scope_total = sum(1 for e in evaluations if e.scope_mismatch)
    fa_rate = (
        round(100.0 * false_assurance_total / naive_passing_total, 2)
        if naive_passing_total > 0
        else 0.0
    )
    crit_families = sum(
        1
        for entry in blast_radius_entries
        if entry.impacted_frameworks >= policy.critical_blast_radius_frameworks
    )

    return AuditReport(
        policy_version=policy.policy_version,
        total_families=len(families),
        total_clauses=len(clauses),
        naive_passing_clauses=naive_passing_total,
        true_passing_clauses=true_passing_total,
        false_assurance_clauses=false_assurance_total,
        false_assurance_rate_pct=fa_rate,
        stale_evidence_clauses=stale_total,
        scope_mismatch_clauses=scope_total,
        critical_blast_radius_families=crit_families,
        hours_unrationalized=hours_unrationalized,
        hours_naive_dedup=hours_naive_dedup,
        hours_safe_dedup=hours_safe_dedup,
        hours_saved_safe=hours_saved_safe,
        naive_dedup_unsafe_merges=unsafe_merges,
        evaluations=tuple(evaluations),
        blast_radius=tuple(blast_radius_entries),
        dedup_groups=tuple(dedup_groups),
        framework_summary=dict(sorted(fw_stats.items())),
    )
