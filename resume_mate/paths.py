"""Locate bundled resources and writable files in source and installed builds."""
from pathlib import Path
import shutil
import sys

from .settings import DEFAULT_DATA_DIR


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def knowledge_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return DEFAULT_DATA_DIR / "knowledge_base"
    return resource_root() / "knowledge_base"


def default_resume_template() -> Path:
    bundled = resource_root() / "templates" / "resume_template.docx"
    if not getattr(sys, "frozen", False):
        return bundled
    editable = DEFAULT_DATA_DIR / "templates" / "resume_template.docx"
    if not editable.exists() and bundled.is_file():
        editable.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bundled, editable)
    return editable
