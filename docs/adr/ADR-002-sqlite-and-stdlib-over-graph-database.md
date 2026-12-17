# ADR-002: Choose SQLite and Python Stdlib Over a Graph Database

## Status
Accepted

## Context
Control-to-framework relationships form a bipartite graph with family rollups, scope filters, and evidence links. Teams sometimes reach for Neo4j, NetworkX, or external SaaS GRC databases for this shape of problem.

## Decision
Use Python standard library dataclasses for evaluation and SQLite (`data/framework_schema.sql`) for persisted audit views (`v_false_assurance_by_framework` and `v_family_blast_radius`). Runtime dependencies in `pyproject.toml` remain empty.

## Alternatives Considered
- **Neo4j / Cypher service:** Adds container orchestration, credentials, and operational overhead for an 18-family, 98-clause evaluation that runs in milliseconds.
- **Pandas / NetworkX runtime:** Heavy transitive installs complicate air-gapped audit laptops and multi-version CI matrices.

## Consequences
- Positive: Any auditor or hiring engineer clones the repo, runs `make verify` with zero network access, and inspects findings with standard SQL.
- Negative: Very large enterprise GRC graphs (millions of asset-level control instances) would eventually justify an external analytical store.
