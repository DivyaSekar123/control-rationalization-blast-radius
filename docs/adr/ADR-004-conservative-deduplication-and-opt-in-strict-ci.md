# ADR-004: Conservative Deduplication and Opt-In Strict CI Mode

## Status
Accepted

## Context
Two distinct failure modes arise in automated compliance rationalization: merging clauses with conflicting predicate bounds (creating silent assurance gaps), and turning a CI check permanently red on known baseline gaps (teaching engineers to disable or bypass the gate).

## Decision
1. Deduplication (`plan_deduplication`) only merges clauses sharing `(family_id, predicate_key, operator, scope_tag)`, selecting the strictest governing threshold (`max` for `>=`, `min` for `<=`) and refusing to merge conflicting `==` targets.
2. Default CLI execution exits `0` while printing the full comparison table. Strict enforcement (`--strict` or `"strict_mode": true` in `configs/policy.json`) exits `1` when false assurance exceeds `max_acceptable_false_assurance_pct`.

## Alternatives Considered
- **Family-level merge (18 tests):** Drops 50 distinct threshold/scope signatures and introduces 28 silent failures.
- **Always-failing CI gate on sample fixture:** A permanently red badge obscures genuine regressions.

## Consequences
- Positive: Safe deduplication cuts effort from 637.0h to 409.5h (saving 227.5h, 35.71%) with zero unsafe merges.
- Negative: Teams adopting `--strict` in production must explicitly enable it after establishing their target baseline.
