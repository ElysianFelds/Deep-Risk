"""Run the local Streamlit dashboard server. Launch it from manager.py."""
import os
import sys
from pathlib import Path

def main():
    data_dir = Path(os.environ.get("APPDATA", str(Path.home()))) / "DeepRisk" if os.name == "nt" else Path.home() / ".deeprisk"
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(data_dir)
    app_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    app_file = app_dir / "dashboard.py"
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
