# ADR-003: Define an Offline JSON Wire Adapter Contract

## Status
Accepted

## Context
Enterprise GRC programs store controls and evidence in commercial tools (ServiceNow GRC, Archer, Vanta, Drata) or OSCAL exports. Connecting directly to live SaaS APIs would break offline reproducibility, require secrets, and prevent reviewers from verifying headline metrics.

## Decision
Isolate bundle ingestion and output serialization inside `src/control_blast_radius/adapter.py`. Validate top-level keys (`schema_version`, `families`, `clauses`, `artifacts`), required fields, and object types before constructing domain dataclasses. Fail fast with `ValidationError` (CLI exit code `2`) on malformed input.

## Alternatives Considered
- **Live SaaS REST connectors:** Introduces credential setup, rate limits, and non-deterministic drift.
- **Implicit dict access inside `engine.py`:** Scatters schema assumptions across business logic and produces cryptic `KeyError` crashes.

## Consequences
- Positive: New platform exporters only need to emit the documented JSON wire payload without changing `engine.py`.
- Negative: Mapping real GRC export schemas to this contract requires an upstream translation step.
