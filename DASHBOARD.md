# Signal City dashboard and Windows app

The project includes a cyberpunk-inspired graphical dashboard built on Streamlit. In a development environment, start it with:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

The dashboard reads the existing signal CSV and state store. It offers manual or market-hours continuous scans, account value and Fidelity fill entry, watchlist editing, a beginner mission trail, signal-history charts, and a separate Alpaca paper simulation view. The circular simulation control uses a moving cyberpunk marquee and code effect.

Account Controls includes default margin and cash profiles and an editable Custom profile for risk-per-position, daily-loss pause, drawdown pause, concentration, open positions, and an optional same-day round-trip count guard. Fidelity's current margin flow uses intraday margin; Deep-Risk cannot read Fidelity's live intraday margin, so confirm brokerage rules and use the risk settings as local decision-support controls. The count guard is off in the default margin profile.

Gmail signal alerts can be configured in **Data setup & updates** with a Gmail App Password and tested there. Optional phone alerts can send a short message to a carrier email-to-text gateway. Carrier support varies; test delivery and keep email enabled as a backup. Fidelity orders remain manual; Alpaca paper execution is separate and uses simulated funds.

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
