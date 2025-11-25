#!/usr/bin/env bash
set -euo pipefail
python -m pip install --upgrade pip
pip install pytest flask-sqlalchemy
pytest -q
