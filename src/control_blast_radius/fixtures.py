"""Deterministic 7-framework control crosswalk and evidence fixture generator.

Produces a realistic enterprise GRC corpus spanning NIST CSF 2.0, ISO 27001,
SOC 2 Type II, PCI DSS 4.0, HIPAA, GDPR, and NESA with deliberate awkward cases:
strictness asymmetry, 3 scope-mismatch shortcuts, and 1 stale evidence family.
"""

from __future__ import annotations

import json
from pathlib import Path

from control_blast_radius.models import (
    ControlFamily,
    EvidenceArtifact,
    FrameworkClause,
)

# Deliberate scope-mismatch shortcuts modeled on real audit fieldwork errors:
# (family_id, omitted_scope_tag) falls back to the family's baseline evidence.
SCOPE_SHORTCUTS: set[tuple[str, str]] = {
    ("FAM-01", "cde"),
    ("FAM-01", "ephi"),
    ("FAM-05", "uae_prod"),
    ("FAM-11", "cde"),
}

FAMILY_SPECS: list[dict] = [
    {
        "family_id": "FAM-01",
        "domain": "Logging & Monitoring",
        "title": "Security Audit Log Retention",
        "parent_ref": "NIST DE.CM-01",
        "evidence_domain": "siem_logs",
        "criticality": "HIGH",
        "predicate_key": "log_retention_days",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("DE.CM-01", 90, "enterprise", "Baseline security log retention"),
            "SOC_2_TYPE_II": ("CC7.2", 90, "enterprise", "Monitoring records over window"),
            "ISO_27001": ("A.8.15", 180, "enterprise", "Six-month ISMS log retention"),
            "PCI_DSS_4_0": ("10.5.1", 365, "cde", "12-month cardholder log history"),
            "HIPAA": ("164.316(b)(2)", 2190, "ephi", "6-year ePHI audit record retention"),
            "GDPR": ("Art.30", 180, "pii", "Processing log evidence window"),
            "NESA": ("T5.4.1", 365, "uae_prod", "12-month UAE national IA logging"),
        },
        "evidence": [
            ("EV-01", "enterprise", 42, 90, {"log_retention_days": 180}, "siem", "SecOps"),
        ],
    },
    {
        "family_id": "FAM-02",
        "domain": "Identity & Access",
        "title": "Privileged User Access Review Cadence",
        "parent_ref": "NIST PR.AA-05",
        "evidence_domain": "iam_uar",
        "criticality": "HIGH",
        "predicate_key": "review_cadence_days",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.AA-05", 180, "enterprise", "Semi-annual access validation"),
            "SOC_2_TYPE_II": ("CC6.2", 90, "enterprise", "Quarterly privileged access review"),
            "ISO_27001": ("A.5.18", 180, "enterprise", "Periodic access rights review"),
            "PCI_DSS_4_0": ("7.2.4", 180, "cde", "Semi-annual CDE access review"),
            "HIPAA": ("164.308(a)(4)", 90, "ephi", "Quarterly ePHI workforce review"),
            "NESA": ("T5.2.3", 90, "uae_prod", "Quarterly privileged entitlement check"),
        },
        "evidence": [
            ("EV-02", "enterprise", 35, 90, {"review_cadence_days": 150}, "iga", "IAM"),
        ],
    },
    {
        "family_id": "FAM-03",
        "domain": "Incident Response",
        "title": "External Breach Notification SLA",
        "parent_ref": "NIST RS.CO-02",
        "evidence_domain": "ir_runbook",
        "criticality": "HIGH",
        "predicate_key": "breach_notify_hours",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("RS.CO-02", 168, "enterprise", "7-day stakeholder notification"),
            "SOC_2_TYPE_II": ("CC7.4", 168, "enterprise", "Timely incident communication"),
            "ISO_27001": ("A.5.24", 168, "enterprise", "Defined notification timeframe"),
            "GDPR": ("Art.33", 72, "pii", "72-hour supervisory authority notice"),
            "HIPAA": ("164.404", 1440, "ephi", "60-day breach notification ceiling"),
            "NESA": ("T7.2.1", 24, "uae_prod", "24-hour critical incident escalation"),
        },
        "evidence": [
            ("EV-03", "enterprise", 28, 90, {"breach_notify_hours": 120}, "ir_hub", "CSIRT"),
        ],
    },
    {
        "family_id": "FAM-04",
        "domain": "Cryptography",
        "title": "Encryption Key Rotation Interval",
        "parent_ref": "NIST PR.DS-01",
        "evidence_domain": "kms_config",
        "criticality": "HIGH",
        "predicate_key": "key_rotation_days",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.DS-01", 365, "enterprise", "Annual key lifecycle rotation"),
            "ISO_27001": ("A.8.24", 365, "enterprise", "Cryptographic key management"),
            "SOC_2_TYPE_II": ("CC6.7", 365, "enterprise", "Data protection key rotation"),
            "PCI_DSS_4_0": ("3.7.4", 180, "cde", "Stricter CDE cryptoperiod target"),
            "NESA": ("T5.5.2", 180, "uae_prod", "6-month regulated key rotation"),
        },
        "evidence": [
            ("EV-04", "enterprise", 22, 90, {"key_rotation_days": 365}, "kms", "Platform"),
        ],
    },
    {
        "family_id": "FAM-05",
        "domain": "Identity & Access",
        "title": "Multi-Factor Authentication Coverage",
        "parent_ref": "NIST PR.AA-01",
        "evidence_domain": "idp_policy",
        "criticality": "HIGH",
        "predicate_key": "mfa_coverage_pct",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.AA-01", 95, "enterprise", "High baseline MFA adoption"),
            "SOC_2_TYPE_II": ("CC6.1", 95, "enterprise", "Logical access MFA enforcement"),
            "ISO_27001": ("A.8.5", 95, "enterprise", "Secure authentication controls"),
            "PCI_DSS_4_0": ("8.4.2", 100, "cde", "Mandatory 100% CDE MFA coverage"),
            "HIPAA": ("164.312(d)", 98, "ephi", "Strong ePHI user authentication"),
            "NESA": ("T5.2.1", 100, "uae_prod", "Mandatory 100% privileged MFA"),
        },
        "evidence": [
            ("EV-05", "enterprise", 14, 90, {"mfa_coverage_pct": 96}, "idp", "IAM"),
        ],
    },
    {
        "family_id": "FAM-06",
        "domain": "Vulnerability Management",
        "title": "Critical Vulnerability Remediation SLA",
        "parent_ref": "NIST ID.RA-01",
        "evidence_domain": "vuln_scanner",
        "criticality": "HIGH",
        "predicate_key": "critical_patch_days",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("ID.RA-01", 30, "enterprise", "30-day baseline critical patch"),
            "SOC_2_TYPE_II": ("CC7.1", 30, "enterprise", "Timely vulnerability treatment"),
            "ISO_27001": ("A.8.8", 30, "enterprise", "Technical vulnerability SLA"),
            "PCI_DSS_4_0": ("6.3.3", 15, "cde", "Accelerated CDE critical patching"),
            "HIPAA": ("164.308(a)(1)", 30, "ephi", "Risk-based ePHI patch SLA"),
            "NESA": ("T6.1.3", 14, "uae_prod", "14-day critical vulnerability SLA"),
        },
        "evidence": [
            ("EV-06", "enterprise", 19, 90, {"critical_patch_days": 24}, "qualys", "SecOps"),
        ],
    },
    {
        "family_id": "FAM-07",
        "domain": "Data Residency",
        "title": "In-Region Data Storage Enforcement",
        "parent_ref": "NIST GV.OC-03",
        "evidence_domain": "cloud_config",
        "criticality": "HIGH",
        "predicate_key": "in_region_residency",
        "operator": "==",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("GV.OC-03", False, "enterprise", "No default residency mandate"),
            "GDPR": ("Art.44", True, "pii", "Adequacy or regional transfer gate"),
            "NESA": ("T5.5.4", True, "uae_prod", "Mandatory UAE data residency"),
            "ISO_27001": ("A.5.31", False, "enterprise", "Jurisdiction-dependent clause"),
        },
        "evidence": [
            ("EV-07", "enterprise", 18, 90, {"in_region_residency": False}, "aws_cfg", "Cloud"),
        ],
    },
    {
        "family_id": "FAM-08",
        "domain": "Third-Party Risk",
        "title": "Critical Vendor Reassessment Cycle",
        "parent_ref": "NIST GV.SC-06",
        "evidence_domain": "tprm_registry",
        "criticality": "MEDIUM",
        "predicate_key": "vendor_review_days",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("GV.SC-06", 365, "enterprise", "Annual vendor review cycle"),
            "SOC_2_TYPE_II": ("CC9.2", 365, "enterprise", "Annual subservice org review"),
            "ISO_27001": ("A.5.22", 365, "enterprise", "Supplier service monitoring"),
            "PCI_DSS_4_0": ("12.8.4", 365, "cde", "Annual TPSP compliance check"),
            "HIPAA": ("164.308(b)(1)", 365, "ephi", "Annual BAA review cadence"),
            "GDPR": ("Art.28", 180, "pii", "Semi-annual processor check"),
        },
        "evidence": [
            ("EV-08", "enterprise", 40, 90, {"vendor_review_days": 320}, "tprm", "GRC"),
        ],
    },
    {
        "family_id": "FAM-09",
        "domain": "Business Continuity",
        "title": "Disaster Recovery Test Cadence",
        "parent_ref": "NIST RC.RP-01",
        "evidence_domain": "dr_reports",
        "criticality": "MEDIUM",
        "predicate_key": "dr_test_days",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("RC.RP-01", 365, "enterprise", "Annual recovery test"),
            "ISO_27001": ("A.5.30", 365, "enterprise", "ICT readiness testing"),
            "SOC_2_TYPE_II": ("A1.3", 365, "enterprise", "Annual recovery testing"),
            "PCI_DSS_4_0": ("12.10.2", 365, "cde", "Annual incident/DR exercise"),
            "HIPAA": ("164.308(a)(7)", 365, "ephi", "Contingency plan testing"),
            "NESA": ("T8.1.3", 180, "uae_prod", "Semi-annual DR simulation"),
        },
        "evidence": [
            ("EV-09", "enterprise", 55, 90, {"dr_test_days": 290}, "bcm", "Infra"),
        ],
    },
    {
        "family_id": "FAM-10",
        "domain": "Data Privacy",
        "title": "Data Subject Request Fulfillment SLA",
        "parent_ref": "NIST GV.PO-02",
        "evidence_domain": "privacy_ops",
        "criticality": "MEDIUM",
        "predicate_key": "dsr_sla_days",
        "operator": "<=",
        "scope_parent": "pii",
        "thresholds": {
            "NIST_CSF_2_0": ("GV.PO-02", 45, "pii", "Baseline privacy request SLA"),
            "GDPR": ("Art.12", 30, "pii", "30-day statutory DSR deadline"),
            "HIPAA": ("164.524", 30, "ephi", "30-day patient access SLA"),
            "ISO_27001": ("A.5.34", 45, "pii", "Privacy protection obligations"),
        },
        "evidence": [
            ("EV-10", "pii", 12, 90, {"dsr_sla_days": 26}, "privacy", "Legal"),
        ],
    },
    {
        "family_id": "FAM-11",
        "domain": "Change Management",
        "title": "Production Change Approval Sampling",
        "parent_ref": "NIST PR.PS-02",
        "evidence_domain": "change_tickets",
        "criticality": "MEDIUM",
        "predicate_key": "sample_coverage_pct",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.PS-02", 80, "enterprise", "Sampled change approval rate"),
            "SOC_2_TYPE_II": ("CC8.1", 90, "enterprise", "Representative change sample"),
            "ISO_27001": ("A.8.32", 85, "enterprise", "Change control evidence"),
            "PCI_DSS_4_0": ("6.5.1", 100, "cde", "Full approval trail for CDE"),
            "NESA": ("T6.2.1", 95, "uae_prod", "High coverage change control"),
        },
        "evidence": [
            ("EV-11", "enterprise", 25, 90, {"sample_coverage_pct": 88}, "jira", "EngOps"),
        ],
    },
    {
        "family_id": "FAM-12",
        "domain": "Security Awareness",
        "title": "Annual Workforce Security Training",
        "parent_ref": "NIST PR.AT-01",
        "evidence_domain": "lms_training",
        "criticality": "LOW",
        "predicate_key": "completion_pct",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.AT-01", 90, "enterprise", "General staff training target"),
            "SOC_2_TYPE_II": ("CC2.2", 90, "enterprise", "Security communication training"),
            "ISO_27001": ("A.6.3", 90, "enterprise", "Awareness training completion"),
            "PCI_DSS_4_0": ("12.6.1", 95, "cde", "CDE personnel training rate"),
            "HIPAA": ("164.308(a)(5)", 95, "ephi", "Workforce HIPAA training"),
        },
        "evidence": [
            ("EV-12", "enterprise", 60, 90, {"completion_pct": 97}, "lms", "PeopleOps"),
        ],
    },
    {
        "family_id": "FAM-13",
        "domain": "Network Security",
        "title": "Firewall Rule Review Freshness",
        "parent_ref": "NIST PR.IR-01",
        "evidence_domain": "fw_reviews",
        "criticality": "HIGH",
        "predicate_key": "fw_review_days",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.IR-01", 180, "enterprise", "Semi-annual rule audit"),
            "ISO_27001": ("A.8.20", 180, "enterprise", "Network control review"),
            "SOC_2_TYPE_II": ("CC6.6", 180, "enterprise", "Boundary rule review"),
            "PCI_DSS_4_0": ("1.2.7", 180, "cde", "6-month CDE NSC rule review"),
            "NESA": ("T5.1.2", 90, "uae_prod", "Quarterly firewall recertification"),
        },
        # Awkward case: stale evidence (age_days 125 > max_age_days 90)
        "evidence": [
            ("EV-13", "enterprise", 125, 90, {"fw_review_days": 140}, "fw_mgr", "NetSec"),
        ],
    },
    {
        "family_id": "FAM-14",
        "domain": "Data Loss Prevention",
        "title": "DLP Policy Egress Control Testing",
        "parent_ref": "NIST PR.DS-05",
        "evidence_domain": "dlp_console",
        "criticality": "HIGH",
        "predicate_key": "dlp_enabled",
        "operator": "==",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.DS-05", True, "enterprise", "Data leakage prevention active"),
            "SOC_2_TYPE_II": ("C1.1", True, "enterprise", "Confidential data controls"),
            "ISO_27001": ("A.8.12", True, "enterprise", "Data leakage prevention"),
            "HIPAA": ("164.312(e)", True, "ephi", "ePHI transmission safeguard"),
            "GDPR": ("Art.32", True, "pii", "PII egress technical safeguard"),
        },
        "evidence": [
            ("EV-14", "enterprise", 16, 90, {"dlp_enabled": True}, "dlp", "SecOps"),
        ],
    },
    {
        "family_id": "FAM-15",
        "domain": "Cryptography",
        "title": "TLS Minimum Protocol Standard",
        "parent_ref": "NIST PR.DS-02",
        "evidence_domain": "tls_scan",
        "criticality": "MEDIUM",
        "predicate_key": "min_tls_version",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.DS-02", 1.2, "enterprise", "TLS 1.2 minimum standard"),
            "SOC_2_TYPE_II": ("CC6.7", 1.2, "enterprise", "Encrypted transmission"),
            "ISO_27001": ("A.8.24", 1.2, "enterprise", "Strong transport cryptography"),
            "PCI_DSS_4_0": ("4.2.1", 1.2, "cde", "Strong cryptography in transit"),
            "HIPAA": ("164.312(e)(1)", 1.2, "ephi", "Transmission encryption"),
            "NESA": ("T5.5.1", 1.3, "uae_prod", "Stricter TLS 1.3 baseline"),
        },
        "evidence": [
            ("EV-15", "enterprise", 10, 90, {"min_tls_version": 1.2}, "ssllabs", "NetSec"),
        ],
    },
    {
        "family_id": "FAM-16",
        "domain": "Endpoint Security",
        "title": "EDR Agent Deployment Coverage",
        "parent_ref": "NIST DE.CM-09",
        "evidence_domain": "edr_console",
        "criticality": "HIGH",
        "predicate_key": "edr_coverage_pct",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("DE.CM-09", 95, "enterprise", "Endpoint monitoring coverage"),
            "SOC_2_TYPE_II": ("CC6.8", 95, "enterprise", "Malware prevention coverage"),
            "ISO_27001": ("A.8.7", 95, "enterprise", "Endpoint protection"),
            "PCI_DSS_4_0": ("5.2.1", 100, "cde", "100% CDE anti-malware coverage"),
            "NESA": ("T6.3.1", 99, "uae_prod", "Near-total endpoint coverage"),
        },
        "evidence": [
            ("EV-16", "enterprise", 7, 90, {"edr_coverage_pct": 98}, "edr", "SecOps"),
        ],
    },
    {
        "family_id": "FAM-17",
        "domain": "Backup & Recovery",
        "title": "Immutable Backup Retention Days",
        "parent_ref": "NIST PR.DS-11",
        "evidence_domain": "backup_ops",
        "criticality": "MEDIUM",
        "predicate_key": "backup_retention_days",
        "operator": ">=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.DS-11", 30, "enterprise", "Baseline backup retention"),
            "SOC_2_TYPE_II": ("A1.2", 30, "enterprise", "Recovery backup availability"),
            "ISO_27001": ("A.8.13", 30, "enterprise", "Backup protection"),
            "HIPAA": ("164.308(a)(7)(ii)", 90, "ephi", "Extended ePHI recovery window"),
            "NESA": ("T8.1.2", 90, "uae_prod", "90-day immutable retention"),
        },
        "evidence": [
            ("EV-17", "enterprise", 20, 90, {"backup_retention_days": 60}, "backup", "Infra"),
        ],
    },
    {
        "family_id": "FAM-18",
        "domain": "Identity & Access",
        "title": "Terminated User Deprovisioning SLA",
        "parent_ref": "NIST PR.AA-04",
        "evidence_domain": "hr_iam_sync",
        "criticality": "HIGH",
        "predicate_key": "deprov_hours",
        "operator": "<=",
        "scope_parent": "enterprise",
        "thresholds": {
            "NIST_CSF_2_0": ("PR.AA-04", 24, "enterprise", "24-hour offboarding SLA"),
            "SOC_2_TYPE_II": ("CC6.3", 24, "enterprise", "Timely access revocation"),
            "ISO_27001": ("A.5.18", 24, "enterprise", "Removal of access rights"),
            "PCI_DSS_4_0": ("8.2.6", 24, "cde", "Immediate/same-day revocation"),
            "HIPAA": ("164.308(a)(3)", 24, "ephi", "Workforce termination procedure"),
            "NESA": ("T5.2.4", 4, "uae_prod", "4-hour privileged termination"),
        },
        "evidence": [
            ("EV-18", "enterprise", 15, 90, {"deprov_hours": 18}, "iga", "IAM"),
        ],
    },
]


def build_default_corpus() -> tuple[
    list[ControlFamily], list[FrameworkClause], list[EvidenceArtifact]
]:
    """Build the deterministic 7-framework, 18-family audit corpus."""

    families: list[ControlFamily] = []
    clauses: list[FrameworkClause] = []
    evidence: list[EvidenceArtifact] = []

    for spec in FAMILY_SPECS:
        family_id = spec["family_id"]
        families.append(
            ControlFamily(
                family_id=family_id,
                domain=spec["domain"],
                title=spec["title"],
                parent_framework="NIST_CSF_2_0",
                parent_control_id=spec["parent_ref"],
                evidence_domain=spec["evidence_domain"],
                criticality=spec["criticality"],
            )
        )
        scopes_in_family: set[str] = set()
        for idx, (fw, (ctrl_ref, threshold, scope_tag, rationale)) in enumerate(
            spec["thresholds"].items(), start=1
        ):
            scopes_in_family.add(scope_tag)
            clauses.append(
                FrameworkClause(
                    clause_id=f"{family_id}-{fw}-{idx:02d}",
                    family_id=family_id,
                    framework=fw,
                    control_ref=ctrl_ref,
                    title=spec["title"],
                    scope_tag=scope_tag,
                    predicate_key=spec["predicate_key"],
                    operator=spec["operator"],
                    threshold=threshold,
                    is_baseline=(fw == "NIST_CSF_2_0"),
                    rationale=rationale,
                )
            )
        base_ev_id, base_scope, age_days, max_age_days, attrs, src, owner = spec["evidence"][0]
        evidence.append(
            EvidenceArtifact(
                evidence_id=base_ev_id,
                family_id=family_id,
                evidence_domain=spec["evidence_domain"],
                scope_tag=base_scope,
                age_days=age_days,
                max_age_days=max_age_days,
                attributes=dict(attrs),
                source_system=src,
                owner_team=owner,
            )
        )
        # Create matching scoped artifacts except for deliberate scope-shortcut cases.
        for extra_scope in sorted(scopes_in_family):
            if extra_scope == base_scope:
                continue
            if (family_id, extra_scope) in SCOPE_SHORTCUTS:
                continue
            evidence.append(
                EvidenceArtifact(
                    evidence_id=f"{base_ev_id}-{extra_scope.upper()}",
                    family_id=family_id,
                    evidence_domain=spec["evidence_domain"],
                    scope_tag=extra_scope,
                    age_days=age_days,
                    max_age_days=max_age_days,
                    attributes=dict(attrs),
                    source_system=src,
                    owner_team=owner,
                )
            )

    return families, clauses, evidence


def write_fixture_files(data_dir: str | Path) -> tuple[Path, Path]:
    """Serialize the deterministic corpus into JSON fixture files."""

    target = Path(data_dir)
    target.mkdir(parents=True, exist_ok=True)
    families, clauses, evidence = build_default_corpus()

    crosswalk_path = target / "controls_crosswalk.json"
    evidence_path = target / "evidence_bundle.json"

    crosswalk_payload = {
        "schema_version": "1.0.0",
        "families": [
            {
                "family_id": f.family_id,
                "domain": f.domain,
                "title": f.title,
                "parent_framework": f.parent_framework,
                "parent_control_id": f.parent_control_id,
                "evidence_domain": f.evidence_domain,
                "criticality": f.criticality,
            }
            for f in families
        ],
        "clauses": [
            {
                "clause_id": c.clause_id,
                "family_id": c.family_id,
                "framework": c.framework,
                "control_ref": c.control_ref,
                "title": c.title,
                "scope_tag": c.scope_tag,
                "predicate_key": c.predicate_key,
                "operator": c.operator,
                "threshold": c.threshold,
                "is_baseline": c.is_baseline,
                "rationale": c.rationale,
            }
            for c in clauses
        ],
    }

    evidence_payload = {
        "schema_version": "1.0.0",
        "artifacts": [
            {
                "evidence_id": e.evidence_id,
                "family_id": e.family_id,
                "evidence_domain": e.evidence_domain,
                "scope_tag": e.scope_tag,
                "age_days": e.age_days,
                "max_age_days": e.max_age_days,
                "attributes": e.attributes,
                "source_system": e.source_system,
                "owner_team": e.owner_team,
            }
            for e in evidence
        ],
    }

    crosswalk_path.write_text(json.dumps(crosswalk_payload, indent=2) + "\n", encoding="utf-8")
    evidence_path.write_text(json.dumps(evidence_payload, indent=2) + "\n", encoding="utf-8")
    return crosswalk_path, evidence_path
