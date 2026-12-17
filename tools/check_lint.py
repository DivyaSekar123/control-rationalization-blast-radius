"""Offline AST syntax and line-length linter enforcing <= 100 characters."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINE_LEN = 100
SCAN_DIRS = ("src", "tests", "experiments", "tools")


def main() -> int:
    errors: list[str] = []
    checked = 0
    for dirname in SCAN_DIRS:
        base = ROOT / dirname
        if not base.is_dir():
            continue
        for py_file in sorted(base.rglob("*.py")):
            checked += 1
            text = py_file.read_text(encoding="utf-8")
            rel = py_file.relative_to(ROOT)
            try:
                ast.parse(text, filename=str(rel))
            except SyntaxError as exc:
                errors.append(f"{rel}:{exc.lineno}: syntax error: {exc.msg}")
                continue
            for idx, line in enumerate(text.splitlines(), start=1):
                if len(line) > MAX_LINE_LEN:
                    errors.append(f"{rel}:{idx}: line length {len(line)} > {MAX_LINE_LEN}")

    if errors:
        for err in errors:
            print(err)
        return 1
    print(f"Lint OK: {checked} Python files checked (max line length {MAX_LINE_LEN}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
