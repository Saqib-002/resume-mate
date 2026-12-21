import json
from pathlib import Path

DEFAULT_DATA_DIR = Path.home() / ".resume-bot"
DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_PATH = DEFAULT_DATA_DIR / "settings.json"

def read_settings() -> dict:
    try: return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError): return {}

def database_path() -> Path:
    configured = read_settings().get("database_path")
    path = Path(configured).expanduser() if configured else DEFAULT_DATA_DIR / "resume_bot.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

def output_directory() -> Path:
    configured = read_settings().get("output_directory")
    path = Path(configured).expanduser() if configured else DEFAULT_DATA_DIR / "output"
    path.mkdir(parents=True, exist_ok=True)
    return path

def write_settings(settings: dict) -> None:
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
