#!/bin/bash
# run_test.sh - One-click test runner for SearchableMixin fixes
#
# This script:
# 1. Sets up a Python virtual environment
# 2. Installs required dependencies
# 3. Runs pytest with verbose output
# 4. Reports test results
#
# Usage:
#   bash run_test.sh
#
# Requirements:
#   - Python 3.7+
#   - pip
#   - virtualenv (or venv module)

set -e  # Exit on error

echo "========================================="
echo "SearchableMixin Test Runner"
echo "========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python --version

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    # Windows (Git Bash)
    source venv/Scripts/activate
else
    # Unix/Linux/MacOS
    source venv/bin/activate
fi

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip --quiet

# Install dependencies
echo "Installing dependencies..."
pip install --quiet \
    flask \
    flask-sqlalchemy \
    sqlalchemy \
    pytest \
    pytest-cov

echo ""
echo "Dependencies installed:"
pip list | grep -E "(Flask|SQLAlchemy|pytest)"

echo ""
echo "========================================="
echo "Running Tests"
echo "========================================="
echo ""

# Run pytest with coverage
pytest test_search_empty.py -v --tb=short --cov=models --cov-report=term-missing

# Capture exit code
TEST_EXIT_CODE=$?

echo ""
echo "========================================="
echo "Test Summary"
echo "========================================="

if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "✓ All tests passed!"
else
    echo "✗ Some tests failed (exit code: $TEST_EXIT_CODE)"
fi

echo ""
echo "To run tests manually:"
echo "  source venv/bin/activate  # or venv\\Scripts\\activate on Windows"
echo "  pytest test_search_empty.py -v"

exit $TEST_EXIT_CODE
