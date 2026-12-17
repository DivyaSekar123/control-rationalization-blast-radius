-- Relational schema for multi-framework control rationalization and evidence evaluation.
-- Designed for zero-dependency SQLite audit trails and reproducible SQL queries.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS control_families (
    family_id TEXT PRIMARY KEY,
    domain TEXT NOT NULL,
    title TEXT NOT NULL,
    parent_framework TEXT NOT NULL,
    parent_control_id TEXT NOT NULL,
    evidence_domain TEXT NOT NULL,
    criticality TEXT NOT NULL CHECK (criticality IN ('HIGH', 'MEDIUM', 'LOW'))
);

CREATE TABLE IF NOT EXISTS framework_clauses (
    clause_id TEXT PRIMARY KEY,
    family_id TEXT NOT NULL,
    framework TEXT NOT NULL,
    control_ref TEXT NOT NULL,
    title TEXT NOT NULL,
    scope_tag TEXT NOT NULL,
    predicate_key TEXT NOT NULL,
    operator TEXT NOT NULL CHECK (operator IN ('>=', '<=', '==')),
    threshold_json TEXT NOT NULL,
    is_baseline INTEGER NOT NULL DEFAULT 0 CHECK (is_baseline IN (0, 1)),
    rationale TEXT NOT NULL,
    FOREIGN KEY (family_id) REFERENCES control_families(family_id)
);

CREATE TABLE IF NOT EXISTS evidence_artifacts (
    evidence_id TEXT PRIMARY KEY,
    family_id TEXT NOT NULL,
    evidence_domain TEXT NOT NULL,
    scope_tag TEXT NOT NULL,
    age_days INTEGER NOT NULL,
    max_age_days INTEGER NOT NULL,
    attributes_json TEXT NOT NULL,
    source_system TEXT NOT NULL,
    owner_team TEXT NOT NULL,
    FOREIGN KEY (family_id) REFERENCES control_families(family_id)
);

CREATE TABLE IF NOT EXISTS evaluation_results (
    clause_id TEXT PRIMARY KEY,
    family_id TEXT NOT NULL,
    framework TEXT NOT NULL,
    control_ref TEXT NOT NULL,
    parent_status TEXT NOT NULL CHECK (parent_status IN ('PASS', 'FAIL')),
    actual_status TEXT NOT NULL CHECK (actual_status IN ('PASS', 'FAIL')),
    false_assurance INTEGER NOT NULL CHECK (false_assurance IN (0, 1)),
    stale_evidence INTEGER NOT NULL CHECK (stale_evidence IN (0, 1)),
    gap_summary TEXT NOT NULL,
    FOREIGN KEY (clause_id) REFERENCES framework_clauses(clause_id),
    FOREIGN KEY (family_id) REFERENCES control_families(family_id)
);

CREATE VIEW IF NOT EXISTS v_false_assurance_by_framework AS
SELECT
    framework,
    COUNT(*) AS total_clauses,
    SUM(CASE WHEN parent_status = 'PASS' THEN 1 ELSE 0 END) AS naive_passing_clauses,
    SUM(CASE WHEN actual_status = 'PASS' THEN 1 ELSE 0 END) AS true_passing_clauses,
    SUM(false_assurance) AS false_assurance_clauses,
    ROUND(
        100.0 * SUM(false_assurance) /
        NULLIF(SUM(CASE WHEN parent_status = 'PASS' THEN 1 ELSE 0 END), 0),
        2
    ) AS false_assurance_rate_pct
FROM evaluation_results
GROUP BY framework
ORDER BY false_assurance_clauses DESC, framework ASC;

CREATE VIEW IF NOT EXISTS v_family_blast_radius AS
SELECT
    cf.family_id,
    cf.domain,
    cf.criticality,
    COUNT(DISTINCT er.framework) AS mapped_frameworks,
    COUNT(DISTINCT CASE WHEN er.actual_status = 'FAIL' THEN er.framework END)
        AS impacted_frameworks,
    SUM(er.false_assurance) AS silent_failures,
    MAX(er.stale_evidence) AS has_stale_evidence
FROM control_families cf
JOIN evaluation_results er ON cf.family_id = er.family_id
GROUP BY cf.family_id, cf.domain, cf.criticality
ORDER BY impacted_frameworks DESC, silent_failures DESC, cf.family_id ASC;
