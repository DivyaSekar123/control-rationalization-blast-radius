"""Policy configuration loader and validator.

Keeps thresholds, effort assumptions, and strict-mode flags out of Python code
so audit leaders can inspect or override policy decisions in JSON.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from control_blast_radius.models import ValidationError


@dataclass(frozen=True)
class PolicyConfig:
    """Validated runtime policy parameters for rationalization and audit grading."""

    policy_version: str
    audit_window_days: int
    baseline_parent_framework: str
    hours_per_control_test: float
    hours_per_evidence_collection: float
    default_max_evidence_age_days: int
    strict_mode: bool
    allow_merge_if_predicate_looser: bool
    require_exact_scope_match: bool
    require_same_evidence_domain: bool
    max_acceptable_false_assurance_pct: float
    warn_stale_evidence_pct: float
    critical_blast_radius_frameworks: int
    frameworks: tuple[str, ...]


def _require_positive_number(raw: dict[str, Any], key: str) -> float:
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ValidationError(f"Policy field '{key}' must be a positive number.")
    return float(value)


def _require_positive_int(raw: dict[str, Any], key: str) -> int:
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"Policy field '{key}' must be a positive integer.")
    return value


def validate_policy_dict(raw: dict[str, Any]) -> PolicyConfig:
    """Validate a decoded policy dictionary and return a PolicyConfig."""

    if not isinstance(raw, dict):
        raise ValidationError("Policy document must be a JSON object.")

    version = raw.get("policy_version")
    if not isinstance(version, str) or not version.strip():
        raise ValidationError("Policy field 'policy_version' must be a non-empty string.")

    frameworks_raw = raw.get("frameworks")
    if not isinstance(frameworks_raw, list) or not frameworks_raw:
        raise ValidationError("Policy field 'frameworks' must be a non-empty list.")
    frameworks = tuple(str(item).strip() for item in frameworks_raw if str(item).strip())
    if len(frameworks) != len(frameworks_raw):
        raise ValidationError("Policy field 'frameworks' cannot contain blank values.")

    baseline = raw.get("baseline_parent_framework")
    if not isinstance(baseline, str) or baseline not in frameworks:
        raise ValidationError(
            "Policy field 'baseline_parent_framework' must appear in 'frameworks'."
        )

    dedup = raw.get("deduplication_rules", {})
    if not isinstance(dedup, dict):
        raise ValidationError("Policy field 'deduplication_rules' must be an object.")

    thresholds = raw.get("thresholds", {})
    if not isinstance(thresholds, dict):
        raise ValidationError("Policy field 'thresholds' must be an object.")

    max_fa = thresholds.get("max_acceptable_false_assurance_pct", 0.0)
    warn_stale = thresholds.get("warn_stale_evidence_pct", 10.0)
    crit_fw = thresholds.get("critical_blast_radius_frameworks", 3)

    if isinstance(max_fa, bool) or not isinstance(max_fa, (int, float)) or max_fa < 0:
        raise ValidationError("Threshold 'max_acceptable_false_assurance_pct' must be >= 0.")
    if isinstance(warn_stale, bool) or not isinstance(warn_stale, (int, float)) or warn_stale < 0:
        raise ValidationError("Threshold 'warn_stale_evidence_pct' must be >= 0.")
    if isinstance(crit_fw, bool) or not isinstance(crit_fw, int) or crit_fw < 1:
        raise ValidationError("Threshold 'critical_blast_radius_frameworks' must be >= 1.")

    return PolicyConfig(
        policy_version=version,
        audit_window_days=_require_positive_int(raw, "audit_window_days"),
        baseline_parent_framework=baseline,
        hours_per_control_test=_require_positive_number(raw, "hours_per_control_test"),
        hours_per_evidence_collection=_require_positive_number(
            raw, "hours_per_evidence_collection"
        ),
        default_max_evidence_age_days=_require_positive_int(
            raw, "default_max_evidence_age_days"
        ),
        strict_mode=bool(raw.get("strict_mode", False)),
        allow_merge_if_predicate_looser=bool(
            dedup.get("allow_merge_if_predicate_looser", False)
        ),
        require_exact_scope_match=bool(dedup.get("require_exact_scope_match", True)),
        require_same_evidence_domain=bool(dedup.get("require_same_evidence_domain", True)),
        max_acceptable_false_assurance_pct=float(max_fa),
        warn_stale_evidence_pct=float(warn_stale),
        critical_blast_radius_frameworks=crit_fw,
        frameworks=frameworks,
    )


def load_policy(path: str | Path) -> PolicyConfig:
    """Load and validate a policy JSON file from disk."""

    policy_path = Path(path)
    if not policy_path.is_file():
        raise ValidationError(f"Policy file not found: {policy_path}")
    try:
        raw = json.loads(policy_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in policy file {policy_path}: {exc}") from exc
    return validate_policy_dict(raw)
