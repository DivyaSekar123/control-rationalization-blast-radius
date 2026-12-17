"""Unit tests for the offline GRC JSON wire adapter contract."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from control_blast_radius.adapter import (
    load_crosswalk_bundle,
    load_evidence_bundle,
    report_to_dict,
)
from control_blast_radius.config import load_policy
from control_blast_radius.engine import evaluate_corpus
from control_blast_radius.models import ValidationError


class TestWireAdapter(unittest.TestCase):
    def test_committed_crosswalk_bundle_loads_expected_counts(self) -> None:
        families, clauses = load_crosswalk_bundle("data/controls_crosswalk.json")
        self.assertEqual(len(families), 18)
        self.assertEqual(len(clauses), 98)

    def test_committed_evidence_bundle_loads_non_empty_artifacts(self) -> None:
        artifacts = load_evidence_bundle("data/evidence_bundle.json")
        self.assertGreater(len(artifacts), 18)

    def test_missing_crosswalk_file_raises_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            load_crosswalk_bundle("data/missing_crosswalk.json")

    def test_invalid_json_crosswalk_raises_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "cw.json"
            bad.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_crosswalk_bundle(bad)

    def test_non_object_crosswalk_raises_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "cw.json"
            bad.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_crosswalk_bundle(bad)

    def test_crosswalk_missing_required_top_keys_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "cw.json"
            bad.write_text(json.dumps({"schema_version": "1.0.0"}), encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_crosswalk_bundle(bad)

    def test_missing_evidence_file_raises_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            load_evidence_bundle("data/missing_evidence.json")

    def test_invalid_json_evidence_raises_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "ev.json"
            bad.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_evidence_bundle(bad)

    def test_non_object_evidence_bundle_raises_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "ev.json"
            bad.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_evidence_bundle(bad)

    def test_evidence_artifact_with_non_object_attributes_is_rejected(self) -> None:
        payload = {
            "schema_version": "1.0.0",
            "artifacts": [
                {
                    "evidence_id": "E1",
                    "family_id": "F1",
                    "evidence_domain": "dom",
                    "scope_tag": "enterprise",
                    "age_days": 5,
                    "max_age_days": 90,
                    "attributes": ["not", "a", "dict"],
                    "source_system": "s",
                    "owner_team": "o",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "ev.json"
            bad.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_evidence_bundle(bad)

    def test_report_to_dict_serializes_cleanly_to_json(self) -> None:
        policy = load_policy("configs/policy.json")
        families, clauses = load_crosswalk_bundle("data/controls_crosswalk.json")
        evidence = load_evidence_bundle("data/evidence_bundle.json")
        report = evaluate_corpus(families, clauses, evidence, policy)
        payload = report_to_dict(report)
        encoded = json.dumps(payload)
        decoded = json.loads(encoded)
        self.assertEqual(decoded["summary"]["total_clauses"], 98)
        self.assertEqual(len(decoded["evaluations"]), 98)
