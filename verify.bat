@echo off
setlocal
set PYTHONPATH=src
echo [1/4] Running repository hygiene checks...
python tools\check_repo_hygiene.py
if errorlevel 1 exit /b 1
echo [2/4] Running AST and line-length lint...
python tools\check_lint.py
if errorlevel 1 exit /b 1
echo [3/4] Running unit tests and line coverage...
python tools\run_tests.py
if errorlevel 1 exit /b 1
echo [4/4] Checking README numbers against docs/metrics.json...
python tools\check_numbers.py
if errorlevel 1 exit /b 1
echo All offline verification gates passed.
endlocal
