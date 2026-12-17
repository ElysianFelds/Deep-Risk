# Build the Windows control center, dashboard engine, and installer.
$ErrorActionPreference = "Stop"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller

foreach ($folder in @("dist\DeepRiskManager", "dist\DeepRiskDashboard")) {
    if (Test-Path $folder) { Remove-Item $folder -Recurse -Force }
}
python -m PyInstaller --noconfirm --clean --onedir --noconsole --name DeepRiskDashboard --collect-all streamlit --collect-all plotly --collect-all pandas --hidden-import main --hidden-import config --hidden-import data_fetcher --hidden-import indicators --hidden-import regime --hidden-import strategies --hidden-import risk_engine --hidden-import signal_engine --hidden-import state_store --hidden-import notifier --hidden-import alpaca_executor --hidden-import fidelity_import --hidden-import env_setup --add-data "dashboard.py;." run_dashboard.py
if ($LASTEXITCODE -ne 0) { throw "Dashboard packaging failed with exit code $LASTEXITCODE" }

python -m PyInstaller --noconfirm --clean --onedir --noconsole --name DeepRiskManager --hidden-import tkinter manager.py
if ($LASTEXITCODE -ne 0) { throw "Control center packaging failed with exit code $LASTEXITCODE" }

$iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if (-not $iscc) {
    $candidates = @((Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"), (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"))
    $isccPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($isccPath) { $iscc = Get-Item $isccPath }
}
if (-not $iscc) { throw "Inno Setup 6 is required. Install it from https://jrsoftware.org/isinfo.php" }

$tag = $env:GITHUB_REF_NAME
$version = if ($tag -and $tag -match '^v') { $tag.Substring(1) } else { "1.0.0" }
Set-Content -Path "dist\DeepRiskManager\version.txt" -Value $version -Encoding ascii
& $iscc.Source "/DAppVersion=$version" "installer.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with exit code $LASTEXITCODE" }
