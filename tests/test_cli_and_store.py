"""Unit tests for CLI commands, diagnostic output, SQLite store, and fixtures."""

from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from control_blast_radius.cli import main
from control_blast_radius.config import load_policy
from control_blast_radius.engine import evaluate_corpus
from control_blast_radius.fixtures import build_default_corpus, write_fixture_files
from control_blast_radius.store import query_false_assurance_view, write_audit_database


class TestCliAndStore(unittest.TestCase):
    def test_cli_seed_writes_valid_fixture_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["seed", "--data-dir", tmp])
            self.assertEqual(code, 0)
            self.assertTrue((Path(tmp) / "controls_crosswalk.json").is_file())
            self.assertTrue((Path(tmp) / "evidence_bundle.json").is_file())

    def test_cli_audit_compare_exits_zero_in_default_mode(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["audit", "--compare"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("Silent False Assurance", text)
        self.assertIn("NIST_CSF_2_0", text)
        self.assertIn("NESA", text)

    def test_cli_audit_strict_exits_one_when_false_assurance_present(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["audit", "--strict"])
        self.assertEqual(code, 1)

    def test_cli_audit_json_format_outputs_valid_json(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["audit", "--format", "json"])
        self.assertEqual(code, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["summary"]["total_families"], 18)

    def test_cli_audit_returns_two_on_missing_policy(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["audit", "--policy", "configs/missing.json"])
        self.assertEqual(code, 2)
        self.assertIn("Error:", err.getvalue())

    def test_cli_export_db_creates_queryable_sqlite_views(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "audit.sqlite3"
            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["audit", "--export-db", str(db_path)])
            self.assertEqual(code, 0)
            self.assertTrue(db_path.is_file())
            rows = query_false_assurance_view(db_path)
            self.assertEqual(len(rows), 7)
            by_fw = {row["framework"]: row for row in rows}
            self.assertEqual(by_fw["NIST_CSF_2_0"]["false_assurance_clauses"], 0)
            self.assertGreater(by_fw["NESA"]["false_assurance_clauses"], 0)

    def test_sql_diagnostic_queries_execute_cleanly(self) -> None:
        policy = load_policy("configs/policy.json")
        families, clauses, evidence = build_default_corpus()
        report = evaluate_corpus(families, clauses, evidence, policy)
        with tempfile.TemporaryDirectory() as tmp:
            db_path = write_audit_database(
                Path(tmp) / "audit.sqlite3",
                "data/framework_schema.sql",
                families,
                clauses,
                evidence,
                report,
            )
            query_sql = Path("scripts/query_blast_radius.sql").read_text(encoding="utf-8")
            conn = sqlite3.connect(str(db_path))
            try:
                for stmt in query_sql.split(";"):
                    cleaned = stmt.strip()
                    if cleaned:
                        conn.execute(cleaned).fetchall()
            finally:
                conn.close()

    def test_write_fixture_files_roundtrips_identical_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cw, ev = write_fixture_files(tmp)
            self.assertTrue(cw.is_file())
            self.assertTrue(ev.is_file())
            cw_data = json.loads(cw.read_text(encoding="utf-8"))
            self.assertEqual(len(cw_data["families"]), 18)
            self.assertEqual(len(cw_data["clauses"]), 98)

    def test_write_audit_database_overwrites_existing_file_cleanly(self) -> None:
        policy = load_policy("configs/policy.json")
        families, clauses, evidence = build_default_corpus()
        report = evaluate_corpus(families, clauses, evidence, policy)
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "audit.sqlite3"
            write_audit_database(
                db_path, "data/framework_schema.sql", families, clauses, evidence, report
            )
            write_audit_database(
                db_path, "data/framework_schema.sql", families, clauses, evidence, report
            )
            rows = query_false_assurance_view(db_path)
            self.assertEqual(len(rows), 7)

    def test_all_seven_resume_frameworks_are_represented_in_corpus(self) -> None:
        _, clauses, _ = build_default_corpus()
        frameworks = {c.framework for c in clauses}
        expected = {
            "NIST_CSF_2_0",
            "ISO_27001",
            "SOC_2_TYPE_II",
            "PCI_DSS_4_0",
            "HIPAA",
            "GDPR",
            "NESA",
        }
        self.assertEqual(frameworks, expected)
