# Minimal PowerShell helper to run tests on Windows
Set-StrictMode -Version Latest
python -m venv .venv ; .\.venv\Scripts\Activate
pip install -r requirements.txt
pytest -q
