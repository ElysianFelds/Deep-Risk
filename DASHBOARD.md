# Signal City dashboard and Windows app

The project includes a cyberpunk-inspired graphical dashboard built on Streamlit. In a development environment, start it with:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

The dashboard reads the existing signal CSV and state store. It offers one-time scans, plain-language signal explanations, account value and fill entry, watchlist editing, a beginner mission trail, and a signal history chart. It does not change the signal or risk calculations. An approved signal is not a promise or a command to trade.

## Windows setup and control center

The release installer is `Deep-Risk-Setup.exe`. It installs two components: a desktop control center and the local dashboard service. After setup, launch **Deep-Risk Control Center** from the Start Menu or desktop shortcut.

The control center offers three actions:

- **Open Dashboard** starts the local service and opens Signal City in your browser.
- **Check for Updates** checks the latest GitHub Release, downloads and applies it automatically, then reopens the control center. Windows may ask you to approve the update. Your settings and account history stay in place.
- **Uninstall Deep-Risk** starts the Windows uninstaller. It removes the application and preserves your settings, API keys, account data, and logs.

Runtime state, logs, watchlist, and the local `.env` are stored under `%APPDATA%\DeepRisk`, separate from program files.

## Building the installer

Build on Windows with Python 3.11 and Inno Setup 6:

```powershell
./scripts/build_windows.ps1
```

GitHub Actions builds an installer artifact when run manually and attaches it to a GitHub Release when a `v*` tag is pushed. Installing a release over an existing copy updates the app in place.

## First launch

Use **Data setup & updates** in the dashboard to save free Alpaca paper keys. Keys are kept in `.env` under the Windows user profile; never commit this file. Set your account value and watchlist before relying on risk results. Fidelity trades remain manual.
