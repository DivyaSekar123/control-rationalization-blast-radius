"""Unit tests for policy configuration loading and validation."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from control_blast_radius.config import load_policy, validate_policy_dict
from control_blast_radius.models import ValidationError


class TestPolicyConfig(unittest.TestCase):
    def _valid_raw(self) -> dict:
        return json.loads(Path("configs/policy.json").read_text(encoding="utf-8"))

    def test_default_policy_file_loads_successfully(self) -> None:
        policy = load_policy("configs/policy.json")
        self.assertEqual(policy.baseline_parent_framework, "NIST_CSF_2_0")
        self.assertIn("HIPAA", policy.frameworks)
        self.assertIn("NESA", policy.frameworks)

    def test_missing_policy_file_raises_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            load_policy("configs/does_not_exist.json")

    def test_invalid_json_policy_file_raises_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_policy(bad)

    def test_non_object_policy_document_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            validate_policy_dict([])  # type: ignore[arg-type]

    def test_blank_policy_version_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["policy_version"] = "   "
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_empty_frameworks_list_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["frameworks"] = []
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_blank_entry_in_frameworks_list_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["frameworks"].append(" ")
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_baseline_missing_from_frameworks_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["baseline_parent_framework"] = "UNKNOWN"
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_non_object_dedup_rules_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["deduplication_rules"] = "invalid"
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_non_object_thresholds_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["thresholds"] = []
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_negative_false_assurance_threshold_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["thresholds"]["max_acceptable_false_assurance_pct"] = -1
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_negative_warn_stale_threshold_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["thresholds"]["warn_stale_evidence_pct"] = -5
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_zero_critical_blast_radius_threshold_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["thresholds"]["critical_blast_radius_frameworks"] = 0
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_non_positive_hours_per_control_test_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["hours_per_control_test"] = 0
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)

    def test_boolean_audit_window_days_is_rejected(self) -> None:
        raw = self._valid_raw()
        raw["audit_window_days"] = True
        with self.assertRaises(ValidationError):
            validate_policy_dict(raw)
