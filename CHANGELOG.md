# Changelog

All notable changes to `control-rationalization-blast-radius` are recorded here in reverse chronological order.

## v1.0.0 - Verified Release
- Added five ADRs covering typed predicates, SQLite boring-choice rationale, offline GRC wire adapter, conservative deduplication, and measurement boundaries.
- Generated committed SVG hero banner (`docs/banner.svg`), light-background architecture diagram (`docs/architecture.svg`), matplotlib experiment charts, 1280x640 OpenGraph social preview (`assets/social-preview.png`), real stdout replay GIF (`docs/demo.gif`), and zero-CDN interactive GitHub Pages explorer (`docs/index.html` + `docs/.nojekyll`).
- Added cross-version GitHub Actions CI matrix (Python 3.11, 3.12, 3.13) validating hygiene, lint, tests, and committed `docs/metrics.json` anchors.

## v0.2.0 - Tests, Experiments, and Offline Receipts
- Added 76 property and integration tests across `tests/` with 99.78% AST line coverage via `tools/run_tests.py`.
- Added four deterministic experiments writing structured JSON under `docs/experiments/`.
- Added `tools/collect_metrics.py`, `tools/check_numbers.py` (phrase-anchored verification directly against `README.md`), `tools/check_lint.py`, and `tools/check_repo_hygiene.py`.

## v0.1.0 - Core Engine and Scope-Masking Fix
- Implemented typed predicate evaluator, blast-radius rollup, safe deduplication planner, offline JSON adapter, SQLite audit views, and CLI comparison mode.
- **Bug caught by measurement:** Initial corpus tagged all evidence artifacts as `enterprise`, causing `require_exact_scope_match` to force 45 false-assurance clauses (48.39%) and 100% failures on PCI DSS 4.0, HIPAA, and NESA. Separating scoped artifacts (keeping 4 deliberate scope-shortcut cases) reduced false assurance to 28 clauses (30.11%) and isolated true threshold asymmetry.
