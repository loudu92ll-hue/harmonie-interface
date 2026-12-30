"""Ouverture locale des rapports générés par Harmonie."""
import platform
import subprocess
from pathlib import Path
from typing import Optional


def open_report_in_notepad(report_path: Path, interactive: bool = True) -> Optional[str]:
    """Ouvre le rapport avec Notepad sous Windows et retourne la commande PowerShell équivalente."""
    path = Path(report_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    quoted_path = str(path).replace("'", "''")
    command = f"notepad.exe '{quoted_path}'"
    if platform.system() == "Windows" and interactive:
        subprocess.run(["notepad.exe", str(path)], check=False)
    return command
