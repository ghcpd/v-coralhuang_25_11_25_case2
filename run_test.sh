#!/bin/bash
# One-click test runner for SearchableMixin empty result bug fix
# This script installs all dependencies and runs the test suite

set -e  # Exit on any error

echo "=========================================="
echo "SearchableMixin Bug Fix - Test Runner"
echo "=========================================="
echo ""

# Check if Python is available
if ! command -v python &> /dev/null; then
    echo "ERROR: Python is not installed or not in PATH"
    exit 1
fi

echo "Python version:"
python --version
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install --quiet flask flask-sqlalchemy sqlalchemy pytest

if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed successfully"
else
    echo "✗ Failed to install dependencies"
    exit 1
fi
echo ""

# Run tests with verbose output
echo "Running tests..."
echo "=========================================="
python -m pytest test_search_empty.py -v --tb=short

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✓ All tests passed!"
    echo "=========================================="
    exit 0
else
    echo ""
    echo "=========================================="
    echo "✗ Some tests failed"
    echo "=========================================="
    exit 1
fi
