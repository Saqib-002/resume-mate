"""Create and persist a Gmail application draft from a saved generation."""
import json
from ...database import EmailDraft, Job, Session
from ...settings import resolve_generated_path
from ..documents.pdf import resume_pdf_path
from .client import GmailClient


def create_application_draft(job_id, role, company, recipient, generated_content, progress):
    package = json.loads(generated_content)
    response = package["response"]
    resume_path = resolve_generated_path(package["files"]["resume"])
    if resume_path is None or not resume_path.is_file():
        raise FileNotFoundError(f"Could not find the generated resume file: {resume_path or '(no file path saved)'}")
    body = response["cover_letter_html"]
    subject = f"Application for {role} - Saqib Ali Shah"
    progress.emit("Converting resume to PDF…")
    resume_path = str(resume_pdf_path(resume_path))
    progress.emit("Creating Gmail draft…")
    gmail_id = GmailClient.create_draft(recipient, subject, body, resume_path)
    with Session.begin() as session:
        session.add(EmailDraft(job_id=job_id, job_role=role, job_company=company, recipient=recipient,
                               subject=subject, body_html=body, resume_path=resume_path,
                               gmail_draft_id=gmail_id, status="Gmail draft"))
        job = session.get(Job, job_id)
        if job is not None:
            job.stage = "Email drafted"
    progress.emit("Gmail draft created.")
    return company
