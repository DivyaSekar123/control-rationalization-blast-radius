# ADR-005: Measurement Boundary and Synthetic Fixture Limits

## Status
Accepted

## Context
A portfolio repository must distinguish clearly between what an offline deterministic fixture proves and what requires real enterprise audit fieldwork.

## Decision
Publish an explicit measurement boundary in `README.md` and `docs/metrics.json`. Every number in this repository is computed from the committed 7-framework, 18-family, 98-clause seeded corpus (`data/controls_crosswalk.json` and `data/evidence_bundle.json`) and policy effort assumptions in `configs/policy.json`.

## What Survives the Fixture
- Predicate asymmetry math (`>=`, `<=`, `==` strictness ordering).
- Scope-mismatch detection, evidence staleness gating, and safe deduplication invariants.
- Determinism across runs and SQLite audit view correctness.
- Detection of the scope-masking bug discovered between `v0.1.0` commit `38fda18` and `2b929d9`.

## What Requires Real Audit Fieldwork
- Regulatory clause interpretation by a qualified assessor (QSA, HITRUST external assessor, or privacy counsel).
- True organizational evidence completeness across production asset inventories.
- Actual auditor walkthrough hours (the 4.0h test / 2.5h collection figures in `configs/policy.json` are declared assumptions, not stopwatch benchmarks).
- Statistical false-positive/false-negative rates beyond the 93 naive passes in the fixture (`1/93 = 1.08%` resolution floor).
