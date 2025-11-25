# run_test.ps1 - Windows PowerShell test runner for SearchableMixin fixes
#
# This script:
# 1. Sets up a Python virtual environment
# 2. Installs required dependencies
# 3. Runs pytest with verbose output
# 4. Reports test results
#
# Usage:
#   .\run_test.ps1
#
# Requirements:
#   - Python 3.7+
#   - pip

$ErrorActionPreference = "Stop"

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "SearchableMixin Test Runner" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "Checking Python version..." -ForegroundColor Yellow
python --version

# Create virtual environment if it doesn't exist
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install --quiet `
    flask `
    flask-sqlalchemy `
    sqlalchemy `
    pytest `
    pytest-cov

Write-Host ""
Write-Host "Dependencies installed:" -ForegroundColor Green
pip list | Select-String -Pattern "(Flask|SQLAlchemy|pytest)"

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Running Tests" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Run pytest with coverage
pytest test_search_empty.py -v --tb=short --cov=models --cov-report=term-missing

# Capture exit code
$TEST_EXIT_CODE = $LASTEXITCODE

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Test Summary" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan

if ($TEST_EXIT_CODE -eq 0) {
    Write-Host "✓ All tests passed!" -ForegroundColor Green
} else {
    Write-Host "✗ Some tests failed (exit code: $TEST_EXIT_CODE)" -ForegroundColor Red
}

Write-Host ""
Write-Host "To run tests manually:" -ForegroundColor Yellow
Write-Host "  .\venv\Scripts\Activate.ps1"
Write-Host "  pytest test_search_empty.py -v"

exit $TEST_EXIT_CODE
