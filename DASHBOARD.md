# Signal City dashboard and Windows setup

The project now has a graphical dashboard built on Streamlit. Start it in a development environment with:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

The dashboard reads the existing signal CSV and state store. It offers one-time scans, plain-language signal explanations, account value and fill entry, watchlist editing, and a signal history chart. It does not change the signal or risk calculations. An approved signal is not a promise or a command to trade.

## Windows installer

A Windows release build uses PyInstaller to bundle the app and Inno Setup to create `Deep-Risk-Setup.exe`. The installer creates a Start Menu shortcut and an optional desktop shortcut. Launching it opens the local dashboard in your browser. Data files, logs, and the local `.env` are stored under `%APPDATA%\DeepRisk`, separate from installed program files.

Build locally from the repository root on Windows with Python 3.11 and Inno Setup 6:

```powershell
./scripts/build_windows.ps1
```

The GitHub Actions workflow builds an installer artifact when run manually and attaches the installer to a GitHub Release when a `v*` tag is pushed. To update, install the latest release over the current version. The dashboard links to Releases. Uninstall through Windows Settings → Apps → Deep-Risk; user data is preserved.

## First launch

Use Data setup & updates to save free Alpaca paper keys. Keys are kept in `.env` under the Windows user profile; never commit this file. Set your account value and watchlist before relying on risk results. Fidelity trades remain manual.
