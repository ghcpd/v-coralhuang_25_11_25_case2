Set-StrictMode -Version Latest
# Create and activate venv then run tests
python -m venv .venv
# On some environments, you may need to set execution policy
if ((Get-ExecutionPolicy) -ne 'Unrestricted') { Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
