#!/usr/bin/env python3
"""Baut das Paket „RL-JB“ für die Büro-PCs (Windows, ohne installiertes Python), Jan 17.12.2026.

  python paket_bauen.py            -> data/paket/RL-JB/ und data/paket/RL-JB-<version>.zip

Inhalt: eingebettetes Python für Windows (python.org), openpyxl und et_xmlfile (PyPI, reiner Python-Code),
kern.py, rljb.py, anonym.py. Downloads nur mit den Prüfsummen unten, sonst Abbruch. Nichts davon kommt ins Repo.
Auf dem PC: installieren.bat (vom NAS aus) kopiert den Ordner nach %LOCALAPPDATA%\\RL-JB, wenn die Version dort
anders ist. Aufruf danach: %LOCALAPPDATA%\\RL-JB\\rljb.bat <befehl> ... (siehe rljb.py).
"""

import hashlib
import io
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

HIER = Path(__file__).resolve().parent
ZIEL = HIER / "data" / "paket"

# (Datei, Adresse, SHA-256). Prüfsummen von python.org (API release_file) und PyPI (JSON), Stand 17.12.2026.
PYTHON = ("python-3.14.11-embed-amd64.zip",
          "https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip",
          "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964")
RAEDER = [  # (Datei, Adresse, SHA-256, Paketordner im Rad)
    ("openpyxl-3.1.5-py2.py3-none-any.whl",
     "https://files.pythonhosted.org/packages/py2.py3/o/openpyxl/openpyxl-3.1.5-py2.py3-none-any.whl",
     "5282c12b107bffeef825f4617dc029afaf41d0ea60823bbb665ef3079dc79de2", "openpyxl"),
    ("et_xmlfile-2.0.0-py3-none-any.whl",
     "https://files.pythonhosted.org/packages/py3/e/et_xmlfile/et_xmlfile-2.0.0-py3-none-any.whl",
     "7a91720bc756843502c3b7504c77b8fe44217c85c537d85037f0f536151b2caa", "et_xmlfile"),
]
EIGENE = ["kern.py", "rljb.py", "anonym.py"]

RLJB_BAT = '@"%~dp0python\\python.exe" "%~dp0app\\rljb.py" %*\r\n'
INSTALLIEREN_BAT = "\r\n".join([
    "@echo off",
    "rem Kopiert RL-JB nach %LOCALAPPDATA%\\RL-JB, wenn dort eine andere Version liegt. Keine Adminrechte noetig.",
    "setlocal",
    'set "ZIEL=%LOCALAPPDATA%\\RL-JB"',
    'fc /b "%~dp0version.txt" "%ZIEL%\\version.txt" >nul 2>&1 && exit /b 0',
    'robocopy "%~dp0." "%ZIEL%" /MIR /R:2 /W:2 /NJH /NJS /NFL /NDL /NP >nul',
    "if %ERRORLEVEL% GEQ 8 (",
    "  echo RL-JB konnte nicht nach %ZIEL% kopiert werden.",
    "  exit /b 1",
    ")",
    "exit /b 0",
    "",
])


def holen(datei, adresse, pruefsumme, ordner: Path) -> bytes:
    """Aus ordner, sonst laden; immer gegen die Prüfsumme prüfen."""
    pfad = ordner / datei
    if not pfad.exists():
        ordner.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(adresse, timeout=120) as antwort:
            pfad.write_bytes(antwort.read())
    inhalt = pfad.read_bytes()
    ist = hashlib.sha256(inhalt).hexdigest()
    if ist != pruefsumme:
        pfad.unlink()
        raise SystemExit(f"Prüfsumme falsch für {datei}: {ist}. Datei gelöscht, nichts gebaut.")
    return inhalt


def version():
    try:
        h = subprocess.run(["git", "-C", str(HIER), "log", "-1", "--format=%h", "--", *EIGENE],
                           capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        h = "ohne-git"
    return f"{date.today():%Y-%m-%d}-{h}"


def bauen(python_zip: bytes, raeder, ordner: Path, ver: str) -> Path:
    """Stellt ordner/RL-JB zusammen und gibt den Pfad zurück. raeder: [(Radinhalt, Paketordner)]."""
    paket = ordner / "RL-JB"
    if paket.exists():
        shutil.rmtree(paket)
    (paket / "python").mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(python_zip)) as z:
        z.extractall(paket / "python")
    pth = [p for p in (paket / "python").glob("python3*._pth")]
    if len(pth) != 1:
        raise SystemExit("In der Python-ZIP fehlt die ._pth-Datei.")
    zeilen = pth[0].read_text().splitlines()
    pth[0].write_text("\r\n".join(zeilen + ["..\\app"]) + "\r\n")  # app/ in den Suchpfad
    app = paket / "app"
    (app / "LIZENZEN").mkdir(parents=True)
    for rad, name in raeder:
        with zipfile.ZipFile(io.BytesIO(rad)) as z:
            for eintrag in z.namelist():
                if eintrag.startswith(name + "/"):
                    z.extract(eintrag, app)
                elif ".dist-info/" in eintrag and Path(eintrag).name.upper().startswith(("LICENSE", "LICENCE")):
                    (app / "LIZENZEN" / f"{name}-{Path(eintrag).name}").write_bytes(z.read(eintrag))
    for datei in EIGENE:
        shutil.copy2(HIER / datei, app / datei)
    (paket / "rljb.bat").write_text(RLJB_BAT, encoding="ascii")
    (paket / "installieren.bat").write_text(INSTALLIEREN_BAT, encoding="ascii")
    (paket / "version.txt").write_text(ver + "\r\n", encoding="ascii")
    return paket


def main():
    downloads = ZIEL / "downloads"
    python_zip = holen(*PYTHON, downloads)
    raeder = [(holen(d, a, p, downloads), name) for d, a, p, name in RAEDER]
    ver = version()
    paket = bauen(python_zip, raeder, ZIEL, ver)
    zip_pfad = ZIEL / f"RL-JB-{ver}.zip"
    with zipfile.ZipFile(zip_pfad, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(paket.rglob("*")):
            if p.is_file():
                z.write(p, Path("RL-JB") / p.relative_to(paket))
    print(f"Paket: {paket}\nZIP:   {zip_pfad} ({zip_pfad.stat().st_size // 1024} KB)\nVersion: {ver}")


if __name__ == "__main__":
    sys.exit(main())
