"""Windows entry point: launch Streamlit and keep user data out of the install directory."""
import os
import sys
import threading
import webbrowser
from pathlib import Path

def main():
    if os.name == "nt":
        data_dir = Path(os.environ.get("APPDATA", str(Path.home()))) / "DeepRisk"
    else:
        data_dir = Path.home() / ".deeprisk"
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(data_dir)
    app_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    app_file = app_dir / "dashboard.py"
    # Give Streamlit a moment to bind before opening the local dashboard.
    threading.Timer(2.5, lambda: webbrowser.open("http://localhost:8501")).start()
    sys.argv = [
        "streamlit", "run", str(app_file),
        "--server.headless=true",
        "--server.address=127.0.0.1",
        "--server.port=8501",
        "--browser.gatherUsageStats=false",
    ]
    from streamlit.web.cli import main as streamlit_main
    streamlit_main()

if __name__ == "__main__":
    main()
