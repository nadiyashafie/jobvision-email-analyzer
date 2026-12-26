import sys
import os
from pathlib import Path


def get_app_root():
    """پوشه اصلی برنامه"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent


APP_ROOT = get_app_root()

DATA_DIR = APP_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_INTERNAL_DIR = DATA_DIR / "app_internal"
APP_INTERNAL_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "jobvision.db"
XLSX_PATH = DATA_DIR / "resume_analysis.xlsx"
SESSION_PATH = APP_INTERNAL_DIR / "session.json"
RESUME_PATH = APP_INTERNAL_DIR / "resume.json"
CHROME_PROFILE_DIR = APP_INTERNAL_DIR / "chrome_debug_profile"

ENV_PATH = APP_ROOT / ".env"


def find_chrome():
    """پیدا کردن مسیر نصب Google Chrome در ویندوز"""

    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
        ),
    ]

    for path in candidates:
        if os.path.isfile(path):
            return path

    if sys.platform == "win32":
        import winreg

        registry_paths = [
            (
                winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
            ),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
            ),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
            ),
        ]

        for root, reg_path in registry_paths:
            try:
                with winreg.OpenKey(root, reg_path) as key:
                    chrome_path = winreg.QueryValue(key, None)

                    if chrome_path and os.path.isfile(chrome_path):
                        return chrome_path

            except OSError:
                continue

    return None


CHROME_PATH = find_chrome()