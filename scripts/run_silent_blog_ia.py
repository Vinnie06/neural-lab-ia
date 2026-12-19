#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lanceur 100 % silencieux (pythonw + CREATE_NO_WINDOW) pour la tâche planifiée NeuralLab_IA_Daily_09h."""

import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TARGET = BASE_DIR / "auto_publish_ia.py"
VENV_PY = Path(r"C:\Program Files\JARVIS\venv\Scripts\python.exe")


def main() -> int:
    py = str(VENV_PY) if VENV_PY.exists() else "python"
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    res = subprocess.run(
        [py, str(TARGET), *sys.argv[1:]],
        cwd=str(BASE_DIR.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
        env=env,
    )
    return res.returncode


if __name__ == "__main__":
    sys.exit(main())
