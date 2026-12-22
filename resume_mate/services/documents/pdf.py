"""PDF conversion for documents that are attached to Gmail messages."""
from pathlib import Path


def resume_pdf_path(resume_path):
    """Return a PDF copy of a generated DOCX resume, creating it when needed."""
    source = Path(resume_path)
    if source.suffix.lower() != ".docx":
        raise ValueError("The generated resume is not a Word document.")
    target = source.with_suffix(".pdf")
    if target.is_file() and target.stat().st_mtime >= source.stat().st_mtime:
        return target
    try:
        from docx2pdf import convert
        convert(str(source), str(target))
    except Exception as exc:
        raise RuntimeError("Could not convert the resume to PDF. Install Microsoft Word and docx2pdf, then try again.") from exc
    if not target.is_file():
        raise RuntimeError("Resume PDF conversion did not produce a file.")
    return target
