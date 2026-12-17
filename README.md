<p align="center">
  <img src="docs/banner.svg" alt="control-rationalization-blast-radius hero banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/DivyaSekar123/control-rationalization-blast-radius/actions/workflows/ci.yml"><img src="https://github.com/DivyaSekar123/control-rationalization-blast-radius/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://DivyaSekar123.github.io/control-rationalization-blast-radius/"><img src="https://img.shields.io/badge/Interactive-Explorer-0284c7" alt="Interactive Explorer"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%20|%203.12%20|%203.13-3776ab" alt="Python"></a>
  <a href="docs/metrics.json"><img src="https://img.shields.io/badge/Tests-76%20passing-16a34a" alt="Tests"></a>
  <a href="docs/metrics.json"><img src="https://img.shields.io/badge/Coverage-99.78%25-16a34a" alt="Coverage"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-475569" alt="License"></a>
</p>

<p align="center">
  <strong>An evidence-aware multi-framework control analyzer that exposes silent compliance failures hidden inside label-only crosswalks.</strong>
</p>

## The structural impossibility

A compliance crosswalk matrix lists shared control mappings, so it cannot tell you when a passing parent control silently breaks a stricter child requirement underneath. Four questions this repository answers that a spreadsheet crosswalk cannot:

1. Which "passing" parent controls fail stricter HIPAA, GDPR, PCI DSS 4.0, or NESA clauses when graded directly against observed evidence?
2. How many silent failures come from **threshold asymmetry** versus **scope shortcuts** (reusing corporate evidence for cardholder or ePHI environments)?
3. Which single evidence gap propagates across three or more frameworks at once?
4. How many audit hours can be safely deduplicated without merging conflicting predicate bounds?

## Uncomfortable numbers first

On the committed 7-framework corpus (**18 control families**, **98 framework clauses**, zero runtime dependencies):

- **28 silent failures** hide behind green parent labels (**30.11% of naive passes**): **93/98 naive** parent passes drop to **65/98 true** evidence passes once stricter predicates, scopes, and freshness gates run.
- **24 predicate-only** silent failures plus **4 scope-shortcut** failures drive those gaps, and **5 stale evidence** clauses fail across every mapped framework in `FAM-13`.
- **Safe rationalization leaves effort on the table:** conservative predicate-aware deduplication cuts **637.0h unrationalized** down to **409.5h safe** (saves 227.5h, a **35.71% reduction**), while refusing **50 unsafe merges** that a naive family-level rollup takes.
- **Every zero has a resolution floor:** across 93 naive passes, the minimum detectable non-zero error rate is **1/93 (1.08%)**, published as a **1.08% resolution floor** rather than claiming absolute perfection.

All figures are produced by **76 tests** with **99.78% line coverage** and four deterministic experiments, re-checked directly against this README by `tools/check_numbers.py` in CI.

## Quickstart

Prerequisites: Python 3.11+ (zero external runtime packages; `pyyaml` is optional for YAML workflow validation, and `matplotlib`/`pillow` are only needed to regenerate charts and preview images).

```bash
git clone https://github.com/DivyaSekar123/control-rationalization-blast-radius.git
cd control-rationalization-blast-radius

# 1. Produce the headline comparison table (no network, no API keys)
PYTHONPATH=src python3 -m control_blast_radius.cli audit --compare

# 2. Export findings into SQLite and query audit views directly
PYTHONPATH=src python3 -m control_blast_radius.cli audit --export-db /tmp/audit.sqlite3

# 3. Run the complete offline verification gate
make verify
```

## 1. Crosswalk asymmetry hides 28 silent failures behind 93 naive passes

Evaluating the same 18 control families under parent-label propagation (`NIST_CSF_2_0`) versus typed evidence predicates reveals uneven regulatory exposure across frameworks (`docs/experiments/exp1_crosswalk_blind_spot.json`):

| Framework | Clauses | Naive Pass | True Pass | Silent Fail | False Assurance Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| `NIST_CSF_2_0` | 18 | 17 | 17 | 0 | 0.00% |
| `ISO_27001` | 18 | 17 | 17 | 0 | 0.00% |
| `SOC_2_TYPE_II` | 16 | 15 | 13 | 2 | 13.33% |
| `HIPAA` | 13 | 13 | 9 | 4 | 30.77% |
| `GDPR` | 6 | 6 | 3 | 3 | 50.00% |
| `PCI_DSS_4_0` | 13 | 12 | 6 | 6 | 50.00% |
| `NESA` | 14 | 13 | 0 | 13 | 100.00% |

Every `NESA` clause in the corpus carries a stricter regional requirement (such as TLS 1.3, 24-hour incident escalation, 4-hour privileged termination, or UAE data residency) than the corporate baseline, so inheriting `NIST_CSF_2_0` creates total blind-spot risk.

## 2. Safe deduplication saves 227.5h without introducing unsafe merges

Rationalization trades audit effort against assurance risk (`docs/experiments/exp2_dedup_tradeoff.json`). Merging strictly by `(family_id, predicate_key, operator, scope_tag)` and selecting the strictest bound (`max` for `>=`, `min` for `<=`) preserves every stricter clause:

| Strategy | Tests Run | Estimated Hours | Unsafe Merges | Silent Failure Cost |
| --- | ---: | ---: | ---: | ---: |
| Unrationalized (clause-by-clause) | 98 | 637.0h | 0 | 0 |
| Safe predicate-aware dedup | 63 | 409.5h | 0 | 0 |
| Naive family-level dedup | 18 | 117.0h | 50 | 28 |

Hours use declared policy assumptions (`4.0h` test walkthrough + `2.5h` evidence collection per artifact in `configs/policy.json`), so ratios and merge counts are the machine-independent headline figures.

## 3. Five control families create multi-framework blast radius

In `docs/experiments/exp3_blast_radius_propagation.json`, **5 critical families** break three or more frameworks simultaneously:

- **`FAM-13` (Network Security / Firewall Rule Review):** 5/5 frameworks impacted due to stale evidence (`age_days=125 > max_age_days=90`).
- **`FAM-01` (Logging & Monitoring):** 3/7 frameworks impacted (`HIPAA`, `NESA`, `PCI_DSS_4_0`).
- **`FAM-02` (Identity & Access / UAR Cadence):** 3/6 frameworks impacted (`HIPAA`, `NESA`, `SOC_2_TYPE_II`).
- **`FAM-05` (Identity & Access / MFA Coverage):** 3/6 frameworks impacted (`HIPAA`, `NESA`, `PCI_DSS_4_0`).
- **`FAM-11` (Change Management / Approval Sampling):** 3/5 frameworks impacted (`NESA`, `PCI_DSS_4_0`, `SOC_2_TYPE_II`).

## 4. Freshness thresholds move compliance posture by 26 clauses

Sweeping `max_evidence_age_days` across 30d to 180d (`docs/experiments/exp4_staleness_and_boundary_sensitivity.json`) shows how policy staleness rules reshape audit readiness: **43 true passes at 30d** versus **69 true passes at 180d**. Tightening freshness from 90d to 30d drops 22 previously passing clauses without any underlying infrastructure change.

## The bug the measurement found

In the first working build (commit `38fda18`, tagged `v0.1.0`), every evidence artifact in `fixtures.py` carried `scope_tag="enterprise"`, while PCI DSS, HIPAA, and NESA clauses required `cde`, `ephi`, and `uae_prod`. With `require_exact_scope_match=True`, scope mismatches masked true predicate differences and reported **45 false-assurance clauses (48.39%)** with 0 true passes for PCI DSS, HIPAA, and NESA.

Separating scoped evidence artifacts in commit `2b929d9` (keeping only 4 intentional scope-shortcut cases matching real fieldwork errors) dropped silent false assurance to **28 clauses (30.11%)** and restored clear separation between threshold asymmetry (24) and scope shortcuts (4). A regression test (`test_regression_scope_isolation_prevents_100pct_pci_hipaa_masking`) pins this invariant permanently.

## Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="Architecture diagram of control-rationalization-blast-radius" width="100%">
</p>

```text
data/controls_crosswalk.json  --+
data/evidence_bundle.json     --+--> adapter.py + config.py --> engine.py --> cli.py (exit 0/1/2)
configs/policy.json           --+                                  |--------> store.py (SQLite views)
                                                                   |--------> docs/metrics.json + docs/index.html
```

## Evidence

<p align="center">
  <img src="docs/charts/framework_false_assurance.png" alt="Naive crosswalk passes vs evidence-evaluated passes by framework" width="100%">
</p>

<p align="center">
  <img src="docs/charts/dedup_vs_risk_tradeoff.png" alt="Audit effort vs silent compliance failures trade-off" width="100%">
</p>

Terminal replay below is generated from real captured stdout by `tools/record_demo.py` (see [`docs/video/manifest.json`](docs/video/manifest.json) for exact commands, exit codes, and durations):

<p align="center">
  <img src="docs/demo.gif" alt="Real CLI stdout replay demonstrating audit comparison, strict exit code, and receipts check" width="100%">
</p>

## Corpus and awkward cases

The committed fixture (`data/controls_crosswalk.json` and `data/evidence_bundle.json`) spans 7 frameworks across 18 control families and deliberately includes non-trivial audit traps:

- **Mixed operator polarity:** `>=` bounds (log retention, MFA, EDR, TLS, backups) alongside `<=` bounds (UAR cadence, breach SLA, key rotation, patch SLA, offboarding) and `==` booleans (data residency, DLP enabled).
- **4 deliberate scope shortcuts:** `FAM-01` (`cde`, `ephi`), `FAM-05` (`uae_prod`), and `FAM-11` (`cde`) omit scoped evidence and fall back to corporate `enterprise` artifacts.
- **1 stale evidence family:** `FAM-13` (Firewall Rule Review) satisfies its numeric `<= 180d` predicate (`140d`) yet fails freshness (`age_days=125 > 90`), breaking all 5 mapped frameworks.

## What this cannot measure

Recorded in full in [`ADR-005`](docs/adr/ADR-005-measurement-boundary-and-fixture-limits.md):

- **Legal/regulatory interpretation:** Whether a specific clause applies to a business unit requires a QSA, external assessor, or privacy counsel.
- **Production asset completeness:** Fixtures test engine logic, not whether an enterprise CMDB missed shadow cloud accounts.
- **Stopwatch audit effort:** The 4.0h test and 2.5h collection figures in `configs/policy.json` are declared assumptions, not field time-tracking measurements.
- **Statistical error bounds beyond the fixture:** Sample size caps resolution at **1.08% resolution floor** (`1/93`).

## Layout, exit codes, and reproduction

```text
configs/policy.json          # Commented thresholds, effort assumptions, strict_mode
data/framework_schema.sql    # SQLite schema + v_false_assurance_by_framework + v_family_blast_radius
scripts/query_blast_radius.sql  # Reusable SQL diagnostic queries
scripts/verify_offline.sh    # Shell wrapper for hygiene, lint, tests, receipts
src/control_blast_radius/    # Core library (models, config, engine, fixtures, adapter, store, cli)
experiments/run_all.py       # 4 deterministic experiments -> docs/experiments/*.json
tools/                       # Test runner, linter, hygiene gate, receipts, renderers
docs/                        # Banner, architecture SVG, charts, demo GIF, ADRs, Pages explorer
```

CLI exit codes:

- `0`: Evaluation completed (or false assurance within configured policy threshold).
- `1`: Strict policy violation (`--strict` or `"strict_mode": true` when false assurance exceeds threshold).
- `2`: Invalid input, missing file, or schema contract error.

```bash
make hygiene      # Em dashes, AI trailers, forbidden filenames, YAML validity, badge URL casing
make lint         # AST syntax + 100-char line length check
make test         # 76 unittest cases + AST line coverage (junit.xml, coverage.json)
make receipts     # Regenerate docs/metrics.json and verify anchored phrases in README.md
make verify       # Runs hygiene, lint, test, receipts in order
```

## Tech stack and ADRs

| Component | Role | Why chosen here |
| --- | --- | --- |
| Python 3.11+ stdlib | Evaluation engine & CLI | Zero runtime dependencies for air-gapped audit laptops and clean CI |
| SQLite (`framework_schema.sql`) | Persisted audit views | Reviewers inspect findings with SQL without provisioning a graph DB |
| JSON wire adapter (`adapter.py`) | Offline GRC bundle I/O | Decouples core math from SaaS APIs, secrets, and network state |
| Matplotlib & Pillow | Charts, social preview, replay GIF | Deterministic offline evidence assets with no headless browser requirement |

- [ADR-001: Evaluate Typed Evidence Predicates Over Crosswalk Labels](docs/adr/ADR-001-evidence-predicate-model-over-crosswalk-labels.md)
- [ADR-002: Choose SQLite and Python Stdlib Over a Graph Database](docs/adr/ADR-002-sqlite-and-stdlib-over-graph-database.md)
- [ADR-003: Define an Offline JSON Wire Adapter Contract](docs/adr/ADR-003-offline-grc-adapter-contract.md)
- [ADR-004: Conservative Deduplication and Opt-In Strict CI Mode](docs/adr/ADR-004-conservative-deduplication-and-opt-in-strict-ci.md)
- [ADR-005: Measurement Boundary and Synthetic Fixture Limits](docs/adr/ADR-005-measurement-boundary-and-fixture-limits.md)

## The Pivot and future work

**Out of scope (the Pivot):** Live connectors to commercial GRC platforms (ServiceNow GRC, Archer, Vanta, Drata) and LLM extraction of free-text regulatory clauses are intentionally excluded. Trigger condition to add them: an organization exceeding roughly 250 active control families where manual JSON export normalization becomes the dominant bottleneck.

Next logical v2 milestones:
- Add an OSCAL 1.1 catalog importer mapping directly into `adapter.py`.
- Model multi-artifact weighted evidence (partial coverage across business units).
- Track first v2 operational metric: **time-to-remediate critical blast-radius families** across quarterly audit windows.
