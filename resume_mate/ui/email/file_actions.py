"""Open generated documents from email detail views."""
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox
from ...settings import resolve_generated_path


def open_generated_file(parent, path, description):
    file_path = resolve_generated_path(path)
    if file_path and description == "PDF resume" and file_path.suffix.lower() == ".docx":
        try:
            from ...services.documents.pdf import resume_pdf_path
            file_path = resume_pdf_path(file_path)
        except Exception as exc:
            QMessageBox.warning(parent, "Could not prepare PDF", str(exc))
            return
    if not file_path or not file_path.is_file():
        QMessageBox.warning(parent, "Generated file missing", f"Could not find the {description} file:\n{path or '(no file path saved)'}")
        return
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(file_path.resolve()))):
        QMessageBox.warning(parent, "Could not open file", f"Windows could not open the {description} file:\n{file_path}")
