"""Offline test runner with stdlib unittest, JUnit XML, and trace AST line coverage."""

from __future__ import annotations

import ast
import json
import sys
import trace
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
TESTS_DIR = ROOT / "tests"
sys.path.insert(0, str(SRC_DIR))


def _executable_lines(py_file: Path) -> set[int]:
    """Return executable statement line numbers in a Python module via AST."""

    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node,
            (
                ast.Assign,
                ast.AnnAssign,
                ast.AugAssign,
                ast.Return,
                ast.Raise,
                ast.If,
                ast.For,
                ast.While,
                ast.With,
                ast.Try,
                ast.Delete,
                ast.Import,
                ast.ImportFrom,
            ),
        ):
            if hasattr(node, "lineno"):
                lines.add(node.lineno)
        elif isinstance(node, ast.Expr):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            lines.add(node.lineno)
    return lines


def _write_junit(result: unittest.TestResult, total: int, path: Path) -> None:
    suite = ET.Element(
        "testsuite",
        attrib={
            "name": "control-rationalization-blast-radius",
            "tests": str(total),
            "failures": str(len(result.failures)),
            "errors": str(len(result.errors)),
            "skipped": str(len(result.skipped)),
        },
    )
    for test_case, tb in result.failures:
        case = ET.SubElement(suite, "testcase", attrib={"name": str(test_case)})
        fail = ET.SubElement(case, "failure")
        fail.text = tb
    for test_case, tb in result.errors:
        case = ET.SubElement(suite, "testcase", attrib={"name": str(test_case)})
        err = ET.SubElement(case, "error")
        err.text = tb
    tree = ET.ElementTree(suite)
    ET.indent(tree, space="  ")
    tree.write(str(path), encoding="utf-8", xml_declaration=True)


def _discover_and_run() -> unittest.TestResult:
    loader = unittest.TestLoader()
    suite = loader.discover(str(TESTS_DIR), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=1)
    return runner.run(suite)


def main() -> int:
    tracer = trace.Trace(count=1, trace=0)
    result = tracer.runfunc(_discover_and_run)
    counts = tracer.results().counts

    files_cov: dict[str, dict[str, float | int]] = {}
    total_exec = 0
    total_hit = 0
    for py_file in sorted((SRC_DIR / "control_blast_radius").glob("*.py")):
        resolved = str(py_file.resolve())
        exec_lines = _executable_lines(py_file)
        hit_lines = {
            lineno for (fname, lineno), hits in counts.items() if fname == resolved and hits > 0
        }
        covered = len(exec_lines & hit_lines)
        total = len(exec_lines)
        total_exec += total
        total_hit += covered
        pct = round(100.0 * covered / total, 2) if total else 100.0
        rel = str(py_file.relative_to(ROOT))
        files_cov[rel] = {"covered": covered, "total": total, "pct": pct}

    overall_pct = round(100.0 * total_hit / total_exec, 2) if total_exec else 100.0
    cov_payload = {
        "line_coverage_pct": overall_pct,
        "covered_lines": total_hit,
        "total_lines": total_exec,
        "files": files_cov,
    }
    (ROOT / "coverage.json").write_text(
        json.dumps(cov_payload, indent=2) + "\n", encoding="utf-8"
    )
    _write_junit(result, result.testsRun, ROOT / "junit.xml")

    print(
        f"Tests run: {result.testsRun} | Failures: {len(result.failures)} | "
        f"Errors: {len(result.errors)} | Line coverage: {overall_pct:.2f}%"
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
