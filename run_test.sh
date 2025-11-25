#!/usr/bin/env bash
# Minimal runner for UNIX-like shells
set -euo pipefail

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
