"""Typed domain models for frameworks, control clauses, evidence, and audit findings.

Separates schema definitions from evaluation logic so adapters, SQLite storage,
and CLI formatters share a single immutable contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class ValidationError(ValueError):
    """Raised when policy, fixture, or adapter input violates contract rules."""


@dataclass(frozen=True)
class ControlFamily:
    """Canonical control grouping anchored to a parent baseline control."""

    family_id: str
    domain: str
    title: str
    parent_framework: str
    parent_control_id: str
    evidence_domain: str
    criticality: str


@dataclass(frozen=True)
class FrameworkClause:
    """A single framework requirement expressing an explicit evidence predicate."""

    clause_id: str
    family_id: str
    framework: str
    control_ref: str
    title: str
    scope_tag: str
    predicate_key: str
    operator: str
    threshold: Any
    is_baseline: bool
    rationale: str


@dataclass(frozen=True)
class EvidenceArtifact:
    """Observed control evidence with explicit scope, freshness, and attributes."""

    evidence_id: str
    family_id: str
    evidence_domain: str
    scope_tag: str
    age_days: int
    max_age_days: int
    attributes: dict[str, Any]
    source_system: str
    owner_team: str


@dataclass(frozen=True)
class ClauseEvaluation:
    """Comparison of naive parent crosswalk status versus actual predicate status."""

    clause_id: str
    family_id: str
    framework: str
    control_ref: str
    parent_status: str
    actual_status: str
    false_assurance: bool
    stale_evidence: bool
    scope_mismatch: bool
    gap_summary: str


@dataclass(frozen=True)
class BlastRadiusEntry:
    """Aggregated cross-framework failure impact for one canonical control family."""

    family_id: str
    domain: str
    criticality: str
    mapped_frameworks: int
    impacted_frameworks: int
    silent_failures: int
    has_stale_evidence: bool
    affected_framework_names: tuple[str, ...]


@dataclass(frozen=True)
class DeduplicationGroup:
    """Clauses that can share one test safely without loosening a stricter bound."""

    family_id: str
    predicate_key: str
    scope_tag: str
    governing_clause_id: str
    governing_framework: str
    governing_operator: str
    governing_threshold: Any
    covered_clause_ids: tuple[str, ...]
    merged_count: int


@dataclass(frozen=True)
class AuditReport:
    """Complete deterministic output for a crosswalk and evidence evaluation run."""

    policy_version: str
    total_families: int
    total_clauses: int
    naive_passing_clauses: int
    true_passing_clauses: int
    false_assurance_clauses: int
    false_assurance_rate_pct: float
    stale_evidence_clauses: int
    scope_mismatch_clauses: int
    critical_blast_radius_families: int
    hours_unrationalized: float
    hours_naive_dedup: float
    hours_safe_dedup: float
    hours_saved_safe: float
    naive_dedup_unsafe_merges: int
    evaluations: tuple[ClauseEvaluation, ...] = field(default_factory=tuple)
    blast_radius: tuple[BlastRadiusEntry, ...] = field(default_factory=tuple)
    dedup_groups: tuple[DeduplicationGroup, ...] = field(default_factory=tuple)
    framework_summary: dict[str, dict[str, Any]] = field(default_factory=dict)
