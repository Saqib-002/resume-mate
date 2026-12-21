import json
import shutil
from pathlib import Path

DEFAULT_DATA_DIR = Path.home() / ".resume-mate"
DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
DEFAULT_SETTINGS_PATH = DEFAULT_DATA_DIR / "settings.json"
SETTINGS_LOCATION_PATH = DEFAULT_DATA_DIR / "settings_location.json"
LEGACY_DATA_DIR = Path.home() / ".resume-bot"

def _migrate_legacy_data() -> None:
    if not LEGACY_DATA_DIR.is_dir() or DEFAULT_SETTINGS_PATH.exists():
        return
    old_settings = LEGACY_DATA_DIR / "settings.json"
    settings = {}
    if old_settings.exists():
        try:
            settings = json.loads(old_settings.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            settings = {}
    old_db = LEGACY_DATA_DIR / "resume_bot.sqlite3"
    new_db = DEFAULT_DATA_DIR / "resume_mate.sqlite3"
    if old_db.exists() and not new_db.exists():
        shutil.copy2(old_db, new_db)
        settings["database_path"] = str(new_db)
    old_token = LEGACY_DATA_DIR / "gmail_token.json"
    if old_token.exists():
        shutil.copy2(old_token, DEFAULT_DATA_DIR / "gmail_token.json")
    DEFAULT_SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")

_migrate_legacy_data()

def current_settings_path() -> Path:
    try:
        location = json.loads(SETTINGS_LOCATION_PATH.read_text(encoding="utf-8"))
        configured = location.get("settings_path")
        if configured:
            return Path(configured).expanduser()
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    return DEFAULT_SETTINGS_PATH

def read_settings() -> dict:
    try: return json.loads(current_settings_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError): return {}

def database_path() -> Path:
    configured = read_settings().get("database_path")
    path = Path(configured).expanduser() if configured else DEFAULT_DATA_DIR / "resume_mate.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

def output_directory() -> Path:
    configured = read_settings().get("output_directory")
    path = Path(configured).expanduser() if configured else DEFAULT_DATA_DIR / "output"
    path.mkdir(parents=True, exist_ok=True)
    return path

def write_settings(settings: dict, target_path: Path | None = None) -> None:
    destination = Path(target_path).expanduser() if target_path else current_settings_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    if target_path:
        SETTINGS_LOCATION_PATH.write_text(
            json.dumps({"settings_path": str(destination)}, indent=2), encoding="utf-8"
        )
