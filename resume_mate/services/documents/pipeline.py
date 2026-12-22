import json
import re
from datetime import datetime
from pathlib import Path
from .html_word import html_to_word
from .resume_word import build_resume
from ..generation.schema import parse_and_validate
from ...settings import output_directory, validated_settings

def safe_name(value):
    cleaned=re.sub(r"[^\w .-]+","_",value).strip(" .")
    return cleaned or "Job"

def stored_file_path(path):
    """Store generated file paths relative to the configured output directory."""
    try:
        return Path(path).resolve().relative_to(output_directory().resolve()).as_posix()
    except ValueError:
        return str(Path(path).resolve())

def build_documents(job,data):
    root=output_directory()/f"{safe_name(job.company)} - {safe_name(job.role)}"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    root.mkdir(parents=True,exist_ok=True)
    settings = validated_settings()
    filename = settings.get("resume_filename", "{name} - {role}")
    filename = filename.format(name=settings.get("resume_name", "Saqib Ali Shah"), role=job.role, company=job.company)
    resume_path=root/f"{safe_name(filename)}.docx";build_resume(resume_path,data)
    cover_path=None
    if job.cover_letter=="Yes" and data["cover_letter_html"].strip():
        cover_path=root/"Cover Letter.docx";html_to_word(cover_path,data["cover_letter_html"])
    return {"resume":stored_file_path(resume_path),"cover_letter":stored_file_path(cover_path) if cover_path else ""}

def generate_and_build(job, instruction="", progress_callback=None):
    from ..gemini.client import generate_draft
    response=parse_and_validate(generate_draft(job, instruction, progress_callback))
    files=build_documents(job,response)
    return json.dumps({"response":response,"files":files},ensure_ascii=False)
