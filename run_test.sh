#!/usr/bin/env bash
set -euo pipefail

if [ -f "requirements.txt" ]; then
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt
fi

pytest "$@"
