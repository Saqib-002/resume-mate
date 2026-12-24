# Windows installer build

The installer is built from a Windows machine using the tagged source, PyInstaller, and Inno Setup 6.

## Build from v1.0.0

Open PowerShell in a clean checkout of the tag:

```powershell
git checkout v1.0.0
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean packaging\resume_mate.spec
```

Install Inno Setup 6, then compile the installer script:

```powershell
iscc packaging\resume_mate.iss
```

The installer is written to `dist\installer\ResumeMate-Setup-1.0.0-x64.exe`. Test it on a clean Windows 10/11 account before attaching it to the `v1.0.0` GitHub Release. The app bundles its Python runtime and dependencies; users do not need Python installed.

The executable and setup icons use `assets\resume-mate-transparent.ico`. To regenerate it after editing the SVG logo, run `python packaging/make_icon.py` in the build environment.

## Release a later version

Update `AppVersion` in `resume_mate.iss`, create and push the corresponding Git tag, check out that tag, and repeat the build commands. Inno Setup uses the same `AppId` to recognize upgrades. User settings, database, and generated documents remain under `%USERPROFILE%\.resume-mate` and are not removed by uninstall.

## Notes

- This installer targets 64-bit Windows.
- Users still provide their own Gemini key and, optionally, Google OAuth Desktop client JSON. Gmail PDF conversion requires Microsoft Word.
- The executable is not code-signed. Windows SmartScreen may show an unknown-publisher prompt until the app is signed with a trusted certificate.
- Package and review the installer on Windows; this repository's installer has not yet been built or tested here.
