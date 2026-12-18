@echo off
setlocal enabledelayedexpansion
set PYTHONPATH=src

echo [1/4] Checking repository hygiene...
python tools\check_repo_hygiene.py
if errorlevel 1 exit /b 1

echo [2/4] Running lint checks...
python tools\check_lint.py
if errorlevel 1 exit /b 1

echo [3/4] Running unit tests and line coverage...
python tools\run_tests.py
if errorlevel 1 exit /b 1

echo [4/4] Verifying published numbers against README.md...
python tools\check_numbers.py
if errorlevel 1 exit /b 1

echo All verification checks passed.
exit /b 0
