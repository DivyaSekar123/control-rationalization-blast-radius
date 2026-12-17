"""Additional property and edge-case tests verifying invariants across the corpus."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from control_blast_radius.config import load_policy
from control_blast_radius.engine import evaluate_corpus, plan_deduplication
from control_blast_radius.fixtures import SCOPE_SHORTCUTS, build_default_corpus


class TestCorpusInvariants(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = load_policy("configs/policy.json")
        self.families, self.clauses, self.evidence = build_default_corpus()

    def test_every_family_has_exactly_one_baseline_clause(self) -> None:
        for fam in self.families:
            baselines = [c for c in self.clauses if c.family_id == fam.family_id and c.is_baseline]
            self.assertEqual(len(baselines), 1, f"Family {fam.family_id} baseline count != 1")

    def test_every_clause_references_an_existing_family(self) -> None:
        fam_ids = {f.family_id for f in self.families}
        for clause in self.clauses:
            self.assertIn(clause.family_id, fam_ids)

    def test_every_deliberate_scope_shortcut_has_no_matching_artifact(self) -> None:
        pairs = {(e.family_id, e.scope_tag) for e in self.evidence}
        for shortcut in SCOPE_SHORTCUTS:
            self.assertNotIn(shortcut, pairs)

    def test_safe_dedup_covers_every_clause_exactly_once(self) -> None:
        groups, _ = plan_deduplication(self.clauses, self.policy)
        covered = [cid for grp in groups for cid in grp.covered_clause_ids]
        self.assertEqual(len(covered), len(self.clauses))
        self.assertEqual(set(covered), {c.clause_id for c in self.clauses})

    def test_hours_saved_safe_is_non_negative_and_bounded_by_unrationalized(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        self.assertGreaterEqual(report.hours_saved_safe, 0.0)
        self.assertLessEqual(report.hours_saved_safe, report.hours_unrationalized)

    def test_false_assurance_count_matches_sum_across_frameworks(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        fw_sum = sum(st["false_assurance_clauses"] for st in report.framework_summary.values())
        self.assertEqual(fw_sum, report.false_assurance_clauses)

    def test_true_pass_plus_failures_equals_total_clauses(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        fails = sum(1 for ev in report.evaluations if ev.actual_status == "FAIL")
        self.assertEqual(report.true_passing_clauses + fails, report.total_clauses)

    def test_false_assurance_only_occurs_when_parent_passes_and_child_fails(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        for ev in report.evaluations:
            expected = ev.parent_status == "PASS" and ev.actual_status == "FAIL"
            self.assertEqual(ev.false_assurance, expected)

    def test_blast_radius_entries_are_sorted_by_impact_descending(self) -> None:
        report = evaluate_corpus(self.families, self.clauses, self.evidence, self.policy)
        keys = [
            (-e.impacted_frameworks, -e.silent_failures, e.family_id) for e in report.blast_radius
        ]
        self.assertEqual(keys, sorted(keys))

    def test_generated_experiment_json_files_are_valid_utf8_json(self) -> None:
        exp_dir = Path("docs/experiments")
        files = sorted(exp_dir.glob("*.json"))
        self.assertEqual(len(files), 4)
        for fpath in files:
            payload = json.loads(fpath.read_text(encoding="utf-8"))
            self.assertIn("experiment", payload)
