"""Create and persist a Gmail application draft from a saved generation."""
import json
from ...database import EmailDraft, Session
from ..documents.pdf import resume_pdf_path
from .client import GmailClient


def create_application_draft(job_id, role, company, recipient, generated_content, progress):
    package = json.loads(generated_content)
    response = package["response"]
    resume_path = package["files"]["resume"]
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
    progress.emit("Gmail draft created.")
    return company
