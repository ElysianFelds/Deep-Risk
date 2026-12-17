# Build the Windows app folder and installer. Run from the repository root.
$ErrorActionPreference = "Stop"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if (Test-Path "dist\DeepRisk") { Remove-Item "dist\DeepRisk" -Recurse -Force }
python -m PyInstaller --noconfirm --clean --onedir --noconsole --name DeepRisk --collect-all streamlit --collect-all plotly --collect-all pandas --hidden-import main --hidden-import config --hidden-import data_fetcher --hidden-import indicators --hidden-import regime --hidden-import strategies --hidden-import risk_engine --hidden-import signal_engine --hidden-import state_store --hidden-import notifier --hidden-import alpaca_executor --hidden-import fidelity_import --hidden-import env_setup --add-data "dashboard.py;." run_dashboard.py
$iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if (-not $iscc) { throw "Inno Setup 6 is required. Install it from https://jrsoftware.org/isinfo.php" }
$tag = $env:GITHUB_REF_NAME
$version = if ($tag -and $tag -match '^v') { $tag.Substring(1) } else { "1.0.0" }
& $iscc.Source "/DAppVersion=$version" "installer.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with exit code $LASTEXITCODE" }
