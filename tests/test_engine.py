"""Property-based unit tests for the predicate evaluator and blast-radius engine."""

from __future__ import annotations

import unittest
from dataclasses import replace

from control_blast_radius.config import load_policy
from control_blast_radius.engine import (
    evaluate_corpus,
    evaluate_predicate,
    is_stricter_or_equal,
    plan_deduplication,
)
from control_blast_radius.fixtures import build_default_corpus
from control_blast_radius.models import (
    ControlFamily,
    EvidenceArtifact,
    FrameworkClause,
    ValidationError,
)


class TestPredicateEvaluation(unittest.TestCase):
    def test_gte_operator_passes_when_observed_equals_threshold(self) -> None:
        self.assertTrue(evaluate_predicate(">=", 365, 365))

    def test_gte_operator_passes_when_observed_exceeds_threshold(self) -> None:
        self.assertTrue(evaluate_predicate(">=", 400, 365))

    def test_gte_operator_fails_when_observed_below_threshold(self) -> None:
        self.assertFalse(evaluate_predicate(">=", 180, 365))

    def test_lte_operator_passes_when_observed_equals_threshold(self) -> None:
        self.assertTrue(evaluate_predicate("<=", 72, 72))

    def test_lte_operator_passes_when_observed_below_threshold(self) -> None:
        self.assertTrue(evaluate_predicate("<=", 24, 72))

    def test_lte_operator_fails_when_observed_exceeds_threshold(self) -> None:
        self.assertFalse(evaluate_predicate("<=", 120, 72))

    def test_equality_operator_matches_booleans_accurately(self) -> None:
        self.assertTrue(evaluate_predicate("==", True, True))
        self.assertFalse(evaluate_predicate("==", False, True))

    def test_equality_operator_matches_strings_accurately(self) -> None:
        self.assertTrue(evaluate_predicate("==", "uae", "uae"))
        self.assertFalse(evaluate_predicate("==", "us", "uae"))

    def test_unsupported_operator_raises_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            evaluate_predicate("!=", 1, 2)

    def test_ordering_operator_rejects_boolean_inputs(self) -> None:
        with self.assertRaises(ValidationError):
            evaluate_predicate(">=", True, 1)

    def test_ordering_operator_rejects_non_numeric_inputs(self) -> None:
        with self.assertRaises(ValidationError):
            evaluate_predicate("<=", "90", 90)


class TestStrictnessOrdering(unittest.TestCase):
    def _clause(
        self, cid: str, key: str, op: str, threshold: object, scope: str = "enterprise"
    ) -> FrameworkClause:
        return FrameworkClause(
            clause_id=cid,
            family_id="F1",
            framework="FW",
            control_ref="R1",
            title="t",
            scope_tag=scope,
            predicate_key=key,
            operator=op,
            threshold=threshold,
            is_baseline=False,
            rationale="r",
        )

    def test_higher_gte_bound_is_stricter_or_equal(self) -> None:
        c_strict = self._clause("a", "days", ">=", 365)
        c_loose = self._clause("b", "days", ">=", 90)
        self.assertTrue(is_stricter_or_equal(c_strict, c_loose))
        self.assertFalse(is_stricter_or_equal(c_loose, c_strict))

    def test_lower_lte_bound_is_stricter_or_equal(self) -> None:
        c_strict = self._clause("a", "hours", "<=", 24)
        c_loose = self._clause("b", "hours", "<=", 168)
        self.assertTrue(is_stricter_or_equal(c_strict, c_loose))
        self.assertFalse(is_stricter_or_equal(c_loose, c_strict))

    def test_equality_requires_identical_target(self) -> None:
        c_true = self._clause("a", "flag", "==", True)
        c_false = self._clause("b", "flag", "==", False)
        self.assertTrue(is_stricter_or_equal(c_true, c_true))
        self.assertFalse(is_stricter_or_equal(c_true, c_false))

    def test_mismatched_predicate_keys_are_incomparable(self) -> None:
        self.assertFalse(
            is_stricter_or_equal(
                self._clause("a", "k1", ">=", 10),
                self._clause("b", "k2", ">=", 5),
            )
        )

    def test_mismatched_operators_are_incomparable(self) -> None:
        self.assertFalse(
            is_stricter_or_equal(
                self._clause("a", "k1", ">=", 10),
                self._clause("b", "k1", "<=", 10),
            )
        )


class TestEngineAndDeduplication(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = load_policy("configs/policy.json")
        self.families, self.clauses, self.evidence = build_default_corpus()

    def test_default_corpus_evaluation_is_deterministic_across_runs(self) -> None:
        first = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        second = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        self.assertEqual(first.false_assurance_clauses, second.false_assurance_clauses)
        self.assertEqual(first.true_passing_clauses, second.true_passing_clauses)
        self.assertEqual(first.hours_saved_safe, second.hours_saved_safe)

    def test_default_corpus_surfaces_silent_false_assurance(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        self.assertGreater(report.false_assurance_clauses, 0)
        self.assertLess(report.true_passing_clauses, report.naive_passing_clauses)

    def test_regression_scope_isolation_prevents_100pct_pci_hipaa_masking(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        self.assertGreater(report.framework_summary["HIPAA"]["true_passing_clauses"], 0)
        self.assertGreater(report.framework_summary["PCI_DSS_4_0"]["true_passing_clauses"], 0)

    def test_stale_firewall_evidence_fails_all_mapped_frameworks(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        fam13 = next(e for e in report.blast_radius if e.family_id == "FAM-13")
        self.assertTrue(fam13.has_stale_evidence)
        self.assertEqual(fam13.impacted_frameworks, fam13.mapped_frameworks)

    def test_empty_families_raises_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            evaluate_corpus([], self.clauses, self.evidence, self.policy)

    def test_empty_clauses_raises_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            evaluate_corpus(self.families, [], self.evidence, self.policy)

    def test_unknown_family_reference_raises_validation_error(self) -> None:
        bad = replace(self.clauses[0], family_id="UNKNOWN-99")
        with self.assertRaises(ValidationError):
            evaluate_corpus(self.families, [bad], self.evidence, self.policy)

    def test_missing_evidence_artifact_fails_clause_cleanly(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, [], self.policy)
        self.assertEqual(report.true_passing_clauses, 0)
        self.assertEqual(report.naive_passing_clauses, 0)

    def test_missing_attribute_in_evidence_fails_clause(self) -> None:
        fam = ControlFamily("F1", "D", "T", "NIST_CSF_2_0", "R1", "dom", "HIGH")
        cl = FrameworkClause(
            "C1", "F1", "NIST_CSF_2_0", "R1", "T", "enterprise", "missing_key", ">=", 1, True, "r"
        )
        ev = EvidenceArtifact("E1", "F1", "dom", "enterprise", 5, 90, {}, "sys", "team")
        rep = evaluate_corpus([fam], [cl], [ev], self.policy)
        self.assertEqual(rep.true_passing_clauses, 0)
        self.assertIn("missing attribute", rep.evaluations[0].gap_summary)

    def test_conflicting_equality_clauses_do_not_merge_in_dedup(self) -> None:
        cl_a = FrameworkClause(
            "C1", "F1", "NIST_CSF_2_0", "R1", "T", "enterprise", "res", "==", False, True, "r"
        )
        cl_b = FrameworkClause(
            "C2", "F1", "GDPR", "R2", "T", "enterprise", "res", "==", True, False, "r"
        )
        groups, unsafe = plan_deduplication([cl_a, cl_b], self.policy)
        self.assertEqual(len(groups), 2)
        self.assertEqual(unsafe, 1)

    def test_safe_dedup_chooses_strictest_governing_threshold_for_gte(self) -> None:
        groups, _ = plan_deduplication(self.clauses, self.policy)
        fam1_ent = next(
            g for g in groups if g.family_id == "FAM-01" and g.scope_tag == "enterprise"
        )
        self.assertEqual(fam1_ent.governing_threshold, 180)
        self.assertEqual(fam1_ent.governing_framework, "ISO_27001")

    def test_safe_dedup_chooses_strictest_governing_threshold_for_lte(self) -> None:
        groups, _ = plan_deduplication(self.clauses, self.policy)
        fam2_ent = next(
            g for g in groups if g.family_id == "FAM-02" and g.scope_tag == "enterprise"
        )
        self.assertEqual(fam2_ent.governing_threshold, 90)
        self.assertEqual(fam2_ent.governing_framework, "SOC_2_TYPE_II")

    def test_relaxing_scope_match_reduces_scope_driven_failures(self) -> None:
        strict = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        relaxed_pol = replace(self.policy, require_exact_scope_match=False)
        relaxed = evaluate_corpus(self.families, self.clauses, self.evidence, relaxed_pol)
        self.assertLessEqual(relaxed.false_assurance_clauses, strict.false_assurance_clauses)

    def test_age_override_tightens_and_loosens_stale_counts(self) -> None:
        tight = evaluate_corpus(
            self.families,
            self.clauses,
            self.evidence,
            self.policy,
            max_evidence_age_override=30,
        )
        loose = evaluate_corpus(
            self.families,
            self.clauses,
            self.evidence,
            self.policy,
            max_evidence_age_override=180,
        )
        self.assertGreater(tight.stale_evidence_clauses, loose.stale_evidence_clauses)
        self.assertEqual(loose.stale_evidence_clauses, 0)
