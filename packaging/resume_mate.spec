# PyInstaller build definition for the Resume Mate Windows desktop app.
from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / "resume_mate.py")],
    pathex=[str(root)],
    binaries=[],
    datas=[
        (str(root / "assets"), "assets"),
        (str(root / "templates"), "templates"),
        (str(root / "migrations"), "migrations"),
        (str(root / "alembic.ini"), "."),
    ],
    hiddenimports=[
        "alembic.runtime.migration",
        "alembic.ddl.sqlite",
        "pythoncom",
        "win32com.client",
        "keyring.backends.Windows",
        "googleapiclient.discovery",
        "googleapiclient.http",
        "google_auth_oauthlib.flow",
        "openpyxl",
        "PySide6.QtSvg",
        "sqlalchemy.dialects.sqlite",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ResumeMate",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(root / "assets" / "resume-mate-transparent.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ResumeMate",
)
