"""SQLite persistence and SQL audit view helper.

Persists normalized families, clauses, evidence, and evaluation results using
data/framework_schema.sql so compliance analysts can audit findings with SQL.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from control_blast_radius.models import (
    AuditReport,
    ControlFamily,
    EvidenceArtifact,
    FrameworkClause,
)


def write_audit_database(
    db_path: str | Path,
    schema_path: str | Path,
    families: list[ControlFamily],
    clauses: list[FrameworkClause],
    evidence: list[EvidenceArtifact],
    report: AuditReport,
) -> Path:
    """Create or overwrite a SQLite audit database from evaluated results."""

    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()

    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    conn = sqlite3.connect(str(target))
    try:
        conn.executescript(schema_sql)
        conn.executemany(
            """
            INSERT INTO control_families
            (family_id, domain, title, parent_framework, parent_control_id,
             evidence_domain, criticality)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    f.family_id,
                    f.domain,
                    f.title,
                    f.parent_framework,
                    f.parent_control_id,
                    f.evidence_domain,
                    f.criticality,
                )
                for f in families
            ],
        )
        conn.executemany(
            """
            INSERT INTO framework_clauses
            (clause_id, family_id, framework, control_ref, title, scope_tag,
             predicate_key, operator, threshold_json, is_baseline, rationale)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    c.clause_id,
                    c.family_id,
                    c.framework,
                    c.control_ref,
                    c.title,
                    c.scope_tag,
                    c.predicate_key,
                    c.operator,
                    json.dumps(c.threshold),
                    1 if c.is_baseline else 0,
                    c.rationale,
                )
                for c in clauses
            ],
        )
        conn.executemany(
            """
            INSERT INTO evidence_artifacts
            (evidence_id, family_id, evidence_domain, scope_tag, age_days,
             max_age_days, attributes_json, source_system, owner_team)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    e.evidence_id,
                    e.family_id,
                    e.evidence_domain,
                    e.scope_tag,
                    e.age_days,
                    e.max_age_days,
                    json.dumps(e.attributes),
                    e.source_system,
                    e.owner_team,
                )
                for e in evidence
            ],
        )
        conn.executemany(
            """
            INSERT INTO evaluation_results
            (clause_id, family_id, framework, control_ref, parent_status,
             actual_status, false_assurance, stale_evidence, gap_summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    ev.clause_id,
                    ev.family_id,
                    ev.framework,
                    ev.control_ref,
                    ev.parent_status,
                    ev.actual_status,
                    1 if ev.false_assurance else 0,
                    1 if ev.stale_evidence else 0,
                    ev.gap_summary,
                )
                for ev in report.evaluations
            ],
        )
        conn.commit()
    finally:
        conn.close()
    return target


def query_false_assurance_view(db_path: str | Path) -> list[dict[str, Any]]:
    """Read v_false_assurance_by_framework from a built SQLite audit database."""

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("SELECT * FROM v_false_assurance_by_framework").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
