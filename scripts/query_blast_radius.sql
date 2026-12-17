-- Diagnostic queries executed against the generated SQLite audit database.

-- 1. Framework-level false assurance breakdown.
SELECT
    framework,
    total_clauses,
    naive_passing_clauses,
    true_passing_clauses,
    false_assurance_clauses,
    false_assurance_rate_pct
FROM v_false_assurance_by_framework;

-- 2. Top control families where a single evidence gap breaks 3 or more frameworks.
SELECT
    family_id,
    domain,
    criticality,
    mapped_frameworks,
    impacted_frameworks,
    silent_failures
FROM v_family_blast_radius
WHERE impacted_frameworks >= 3
ORDER BY impacted_frameworks DESC, silent_failures DESC, family_id ASC;

-- 3. Individual silent failures hidden behind a passing parent baseline.
SELECT
    framework,
    control_ref,
    family_id,
    gap_summary
FROM evaluation_results
WHERE false_assurance = 1
ORDER BY framework ASC, family_id ASC;
