"""PDF conversion for documents attached to Gmail messages."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CONVERSION_TIMEOUT = 90
CONVERTER_FLAG = "--convert-resume-pdf"


def _log_error(message, *arguments):
    """Keep diagnostics available in the windowed executable."""
    try:
        from ...settings import DEFAULT_DATA_DIR
        with (DEFAULT_DATA_DIR / "pdf-conversion.log").open("a", encoding="utf-8") as log:
            from datetime import datetime
            log.write(f"{datetime.now().isoformat()} {message % arguments}\n")
    except OSError:
        pass


def resume_pdf_path(resume_path):
    """Convert in a separate process so Word cannot indefinitely block the UI."""
    source = Path(resume_path).resolve()
    if source.suffix.lower() != ".docx":
        raise ValueError("The generated resume is not a Word document.")
    target = source.with_suffix(".pdf")
    if target.is_file() and target.stat().st_mtime >= source.stat().st_mtime:
        return target
    with tempfile.TemporaryDirectory(prefix=".resume-mate-pdf-", dir=source.parent) as temporary:
        result_path = Path(temporary) / "result.json"
        temporary_pdf = Path(temporary) / "resume.pdf"
        if getattr(sys, "frozen", False):
            command = [sys.executable, CONVERTER_FLAG]
        else:
            command = [sys.executable, "-m", "resume_mate.services.documents.word_converter"]
        command.extend([str(source), str(temporary_pdf), str(result_path)])
        try:
            process = subprocess.run(
                command,
                timeout=CONVERSION_TIMEOUT,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired as exc:
            _log_error("Word PDF conversion timed out for %s", source)
            raise RuntimeError(
                "Word did not finish converting the resume within 90 seconds. "
                "Close any Word dialogs and try again."
            ) from exc
        if result_path.is_file():
            result = json.loads(result_path.read_text(encoding="utf-8"))
            if not result.get("success"):
                detail = result.get("error", "Unknown conversion error")
                _log_error("Word PDF conversion failed: %s", detail)
                raise RuntimeError(f"Could not convert the resume to PDF: {detail}")
        else:
            _log_error("PDF converter exited without a result (code %s)", process.returncode)
            raise RuntimeError(f"PDF converter exited without a result (code {process.returncode}).")
        if process.returncode or not temporary_pdf.is_file():
            raise RuntimeError("Resume PDF conversion did not produce a file.")
        os.replace(temporary_pdf, target)
    return target
