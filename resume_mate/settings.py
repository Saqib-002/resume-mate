import json
import os
import shutil
import tempfile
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
    try:
        value = json.loads(current_settings_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def load_settings_file(path: Path) -> dict:
    """Read a settings file without silently accepting invalid JSON."""
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Settings must be a JSON object.")
    return value


def activate_settings_file(path: Path) -> None:
    """Remember the selected file without modifying its contents."""
    _atomic_json_write(SETTINGS_LOCATION_PATH, {"settings_path": str(path.expanduser().resolve())})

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


def resolve_generated_path(value: str | Path | None) -> Path | None:
    """Resolve current and legacy generated document paths."""
    if not value:
        return None
    path = Path(value).expanduser()
    if path.is_absolute():
        if path.is_file():
            return path
        current_root = output_directory().resolve()
        # Recover legacy absolute paths after an output directory was moved,
        # even when its former location was never recorded in settings.
        parts = path.parts
        for index, part in enumerate(parts):
            if part.casefold() == current_root.name.casefold() and index + 1 < len(parts):
                candidate = current_root.joinpath(*parts[index + 1:])
                if candidate.is_file():
                    return candidate
        # Older drafts stored absolute paths. If their directory tree moved with
        # the output folder, retain the path relative to that folder.
        old_root_value = read_settings().get("previous_output_directory")
        old_root = Path(old_root_value).expanduser() if old_root_value else None
        if old_root is not None and old_root.is_absolute():
            try:
                relative = path.relative_to(old_root)
                candidate = output_directory() / relative
                if candidate.is_file():
                    return candidate
            except ValueError:
                pass
        return path
    return output_directory() / path

def write_settings(settings: dict, target_path: Path | None = None) -> None:
    if not isinstance(settings, dict):
        raise TypeError("Settings must be a JSON object.")
    destination = Path(target_path).expanduser() if target_path else current_settings_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(settings, temporary, indent=2)
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()
    if target_path:
        _atomic_json_write(SETTINGS_LOCATION_PATH, {"settings_path": str(destination)})


def _atomic_json_write(destination: Path, value: dict) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(value, temporary, indent=2)
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def validated_settings(settings: dict | None = None) -> dict:
    """Return a copy with safe values for settings consumed by core services."""
    result = dict(settings if settings is not None else read_settings())
    model = result.get("gemini_model")
    if not isinstance(model, str) or not model.strip():
        result["gemini_model"] = "gemini-3.8-flash"
    attempts = result.get("gemini_attempts_per_key", 2)
    try:
        result["gemini_attempts_per_key"] = max(1, min(10, int(attempts)))
    except (TypeError, ValueError, OverflowError):
        result["gemini_attempts_per_key"] = 2
    for key in ("database_path", "output_directory", "resume_template", "gmail_oauth_client_file"):
        value = result.get(key)
        if value is not None and not isinstance(value, str):
            result.pop(key)
    filename = result.get("resume_filename", "{name} - {role}")
    if not isinstance(filename, str) or not filename.strip():
        result["resume_filename"] = "{name} - {role}"
    else:
        try:
            filename.format(name="Candidate", role="Role", company="Company")
        except (KeyError, IndexError, ValueError):
            result["resume_filename"] = "{name} - {role}"
    return result
