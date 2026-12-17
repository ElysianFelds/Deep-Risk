"""Deep-Risk desktop control center: open the dashboard, install updates, or uninstall."""
import base64
import os
import re
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from tkinter import messagebox
import webbrowser

import requests

REPO_API = "https://api.github.com/repos/ElysianFelds/Deep-Risk/releases/latest"
DASHBOARD_URL = "http://127.0.0.1:8501"
WINDOWS_NO_CONSOLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)

def install_dir():
    return Path(sys.executable).resolve().parent

def app_version():
    try:
        return (install_dir() / "version.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return "development"

def data_dir():
    return Path(os.environ.get("APPDATA", str(Path.home()))) / "DeepRisk"

class DeepRiskManager:
    def __init__(self, root):
        self.root = root
        root.title("Deep-Risk | Signal City")
        root.geometry("560x510")
        root.minsize(520, 470)
        root.configure(bg="#0b101c")
        root.protocol("WM_DELETE_WINDOW", root.destroy)

        tk.Label(root, text="SIGNAL CITY", bg="#0b101c", fg="#55f2d3",
                 font=("Segoe UI", 24, "bold")).pack(pady=(28, 2))
        tk.Label(root, text="DEEP-RISK CONTROL CENTER", bg="#0b101c", fg="#dce6f8",
                 font=("Segoe UI", 11, "bold")).pack()
        tk.Label(root, text=f"Version {app_version()}", bg="#0b101c", fg="#95a5bf",
                 font=("Segoe UI", 9)).pack(pady=(6, 18))

        self.status = tk.StringVar(value="Your dashboard and settings are stored on this PC.")
        tk.Label(root, textvariable=self.status, bg="#0b101c", fg="#c5cde0",
                 wraplength=470, justify="center", font=("Segoe UI", 10)).pack(pady=(0, 12))
        self.progress = ttk.Progressbar(root, mode="indeterminate", length=300)
        self.buttons = []

        self.button("OPEN DASHBOARD", self.open_dashboard, primary=True)
        self.button("CHECK FOR UPDATES", self.check_updates)
        self.button("UNINSTALL DEEP-RISK", self.uninstall)

        tk.Label(root, text="Your account data and API keys stay in your Windows profile.",
                 bg="#0b101c", fg="#8191aa", font=("Segoe UI", 9),
                 wraplength=480).pack(pady=(24, 2))
        tk.Label(root, text="Fidelity orders are always placed by you. Paper trading uses simulated funds.",
                 bg="#0b101c", fg="#8191aa", font=("Segoe UI", 9),
                 wraplength=480, justify="center").pack(pady=(0, 18))

    def button(self, label, command, primary=False):
        color = "#123a3d" if primary else "#151e2d"
        border = "#45e4cb" if primary else "#33435d"
        button = tk.Button(self.root, text=label, command=command, bg=color, fg="#f2fbff",
                           activebackground="#21344c", activeforeground="#ffffff",
                           font=("Segoe UI", 11, "bold"), relief="flat", bd=0,
                           highlightthickness=1, highlightbackground=border,
                           cursor="hand2", width=32, height=2)
        button.pack(pady=6)
        self.buttons.append(button)

    def open_dashboard(self):
        self.status.set("Starting your local dashboard…")
        self.root.update_idletasks()
        try:
            health = requests.get(DASHBOARD_URL + "/_stcore/health", timeout=0.7)
            if not health.ok:
                raise requests.RequestException("Dashboard health endpoint is not ready.")
        except requests.RequestException:
            executable = install_dir() / "DeepRiskDashboard" / "DeepRiskDashboard.exe"
            if not executable.exists():
                messagebox.showerror("Dashboard not found", "The dashboard files are missing. Run the installer again to repair Deep-Risk.")
                self.status.set("Dashboard files not found.")
                return
            data_dir().mkdir(parents=True, exist_ok=True)
            try:
                subprocess.Popen([str(executable)], cwd=str(data_dir()),
                                 creationflags=WINDOWS_NO_CONSOLE)
            except OSError as exc:
                messagebox.showerror("Could not open dashboard", str(exc))
                self.status.set("Dashboard could not start.")
                return
        self.wait_for_dashboard(0)

    def open_cockpit_window(self):
        candidates = []
        for root in (os.environ.get("PROGRAMFILES(X86)"), os.environ.get("PROGRAMFILES"), os.environ.get("LOCALAPPDATA")):
            if root:
                base = Path(root)
                candidates.extend([
                    base / "Microsoft" / "Edge" / "Application" / "msedge.exe",
                    base / "Google" / "Chrome" / "Application" / "chrome.exe",
                ])
        browser = next((path for path in candidates if path.exists()), None)
        if browser:
            data_dir().mkdir(parents=True, exist_ok=True)
            subprocess.Popen([str(browser), f"--app={DASHBOARD_URL}", "--new-window"],
                             cwd=str(data_dir()), creationflags=WINDOWS_NO_CONSOLE)
            self.status.set("Signal City opened in its cockpit window.")
        else:
            webbrowser.open(DASHBOARD_URL, new=1)
            self.status.set("Signal City opened in your default browser.")

    def wait_for_dashboard(self, attempt):
        try:
            response = requests.get(DASHBOARD_URL + "/_stcore/health", timeout=0.5)
            if response.ok:
                self.open_cockpit_window()
                return
        except requests.RequestException:
            pass
        if attempt >= 20:
            self.status.set("Still starting. The dashboard will open when it is ready.")
            return
        self.root.after(500, lambda: self.wait_for_dashboard(attempt + 1))

    def check_updates(self):
        self.status.set("Checking GitHub Releases…")
        self.root.update_idletasks()
        try:
            response = requests.get(REPO_API, timeout=10, headers={"Accept": "application/vnd.github+json"})
            if response.status_code == 404:
                messagebox.showinfo("No release yet", "There is no published Windows installer yet. Check again after a release is published.")
                self.status.set("No release has been published yet.")
                return
            response.raise_for_status()
            release = response.json()
            tag = str(release.get("tag_name", "")).strip()
            asset = next((x for x in release.get("assets", [])
                          if str(x.get("name", "")).lower() == "deep-risk-setup.exe"), None)
            if not asset:
                messagebox.showinfo("Installer not found", "The latest release does not include the Windows setup file yet.")
                self.status.set("No Windows installer asset was found.")
                return
            current = app_version()
            newest = tag[1:] if tag.lower().startswith("v") else tag
            if current == newest:
                messagebox.showinfo("You're up to date", f"Deep-Risk {current} is the latest release.")
                self.status.set("You have the latest version.")
                return
            if not messagebox.askyesno("Update available",
                    f"Deep-Risk {newest} is available (installed: {current}).\n\nDownload and apply the update now? Control Center will close briefly, Windows may ask for permission, and Control Center will reopen when finished. Your saved data will be kept."):
                self.status.set("Update postponed.")
                return
            self.download_and_install(asset["browser_download_url"], newest)
        except requests.RequestException as exc:
            messagebox.showerror("Update check failed", f"Could not reach GitHub.\n\n{exc}")
            self.status.set("Could not check for updates.")

    def download_and_install(self, url, version):
        self.status.set(f"Downloading Deep-Risk {version}…")
        self.progress.pack(pady=(0, 8))
        self.progress.start(12)
        for button in self.buttons:
            button.configure(state="disabled")
        threading.Thread(target=self._apply_update, args=(url, version), daemon=True).start()

    @staticmethod
    def _ps_encoded(value):
        return base64.b64encode(str(value).encode("utf-16le")).decode("ascii")

    def _apply_update(self, url, version):
        target = None
        script_path = None
        try:
            response = requests.get(url, timeout=120, stream=True)
            response.raise_for_status()
            safe_version = re.sub(r"[^A-Za-z0-9._-]", "_", version) or "latest"
            target = Path(tempfile.gettempdir()) / f"Deep-Risk-Setup-{safe_version}.exe"
            total = 0
            with target.open("wb") as output:
                for block in response.iter_content(chunk_size=1024 * 256):
                    if block:
                        output.write(block)
                        total += len(block)
            if total < 100_000:
                raise OSError("The downloaded update file is incomplete.")

            installer_b64 = self._ps_encoded(target)
            install_dir_b64 = self._ps_encoded(install_dir())
            script = f"""$encoding = [System.Text.Encoding]::Unicode
$installer = $encoding.GetString([Convert]::FromBase64String('{installer_b64}'))
$installDir = $encoding.GetString([Convert]::FromBase64String('{install_dir_b64}'))
$manager = Join-Path $installDir 'DeepRiskManager.exe'
$parentPid = {os.getpid()}
while (Get-Process -Id $parentPid -ErrorAction SilentlyContinue) {{ Start-Sleep -Milliseconds 300 }}
try {{
    $installerProcess = Start-Process -FilePath $installer -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/CLOSEAPPLICATIONS') -Wait -PassThru
    if ($installerProcess.ExitCode -eq 0) {{
        Start-Process -FilePath $manager
    }} else {{
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show('The update did not complete. Your existing installation and saved data remain in place.', 'Deep-Risk update', 'OK', 'Warning') | Out-Null
    }}
}} catch {{
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show('The update could not be applied. Your existing installation and saved data remain in place.', 'Deep-Risk update', 'OK', 'Error') | Out-Null
}} finally {{
    Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue
}}
"""
            handle, script_name = tempfile.mkstemp(prefix="DeepRiskUpdater-", suffix=".ps1")
            os.close(handle)
            script_path = Path(script_name)
            script_path.write_text(script, encoding="utf-8")
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(script_path)],
                creationflags=WINDOWS_NO_CONSOLE,
            )
            self.root.after(0, self._close_for_update)
        except (requests.RequestException, OSError) as exc:
            if target and target.exists():
                target.unlink(missing_ok=True)
            if script_path and script_path.exists():
                script_path.unlink(missing_ok=True)
            self.root.after(0, lambda error=str(exc): self._update_failed(error))

    def _close_for_update(self):
        self.progress.stop()
        self.status.set("Applying update. Windows may ask you to approve the update.")
        self.root.update_idletasks()
        self.root.destroy()

    def _update_failed(self, error):
        self.progress.stop()
        self.progress.pack_forget()
        for button in self.buttons:
            button.configure(state="normal")
        messagebox.showerror("Update could not start", error)
        self.status.set("Update did not start. Your current version is unchanged.")

    def uninstall(self):
        uninstaller = install_dir() / "unins000.exe"
        if not uninstaller.exists():
            messagebox.showerror("Uninstaller not found", "The uninstaller is missing. Re-run the setup file to repair the installation.")
            return
        try:
            # The native uninstaller provides the single confirmation prompt and explains data retention.
            subprocess.Popen([str(uninstaller)], cwd=str(install_dir()))
            self.root.after(500, self.root.destroy)
        except OSError as exc:
            messagebox.showerror("Could not start uninstaller", str(exc))

def main():
    root = tk.Tk()
    DeepRiskManager(root)
    root.mainloop()

if __name__ == "__main__":
    main()
