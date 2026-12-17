#!/usr/bin/env bash
set -euo pipefail

# Offline verification wrapper that runs hygiene, lint, tests, and receipt checks.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

export PYTHONPATH="$REPO_ROOT/src"

echo "[1/4] Checking repository hygiene..."
python3 tools/check_repo_hygiene.py

echo "[2/4] Checking code style and AST lint..."
python3 tools/check_lint.py

echo "[3/4] Running unit test suite with line coverage..."
python3 tools/run_tests.py

echo "[4/4] Verifying published metrics against README.md..."
python3 tools/check_numbers.py

echo "All offline verification gates passed."
