# ADR-001: Evaluate Typed Evidence Predicates Over Crosswalk Labels

## Status
Accepted

## Context
Standard compliance crosswalk spreadsheets map control references across frameworks using qualitative labels (for example, "NIST DE.CM-01 maps to PCI DSS 10.5.1 and HIPAA 164.316(b)(2)"). When an organization marks the parent control PASS, every linked child row inherits green status even when the child clause requires longer retention, tighter SLAs, higher MFA coverage, or a narrower scope.

## Decision
Represent every framework requirement as a typed predicate tuple: `(predicate_key, operator, threshold, scope_tag)`. Compare observed evidence attributes directly against every child clause rather than propagating parent pass/fail labels.

## Alternatives Considered
- **Weighted crosswalk similarity scores:** Produces a percentage overlap metric that still obscures which stricter clause failed.
- **Manual auditor sign-off column:** Relies on individual memory across 98 clauses and drifts between audit cycles.

## Consequences
- Positive: Isolates exact numerical and boolean gaps (28 silent failures across 93 naive parent passes in the committed corpus).
- Negative: Requires explicit predicate normalization when importing free-text regulatory prose (see ADR-005).
