import os
import sys
from pathlib import Path

VERSION = "1.4.1"
ASSETS = Path(__file__).resolve().parents[1] / "assets"


def storage_path() -> Path:
    if directory := os.getenv("FLET_APP_STORAGE_DATA"):
        return Path(directory) / "okiyici.db"
    if sys.platform == "win32":
        root = Path(os.getenv("LOCALAPPDATA") or Path.home() / "AppData/Local")
    else:
        root = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    return root / "Okıyıcı" / "okiyici.db"

