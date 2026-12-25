"""Background worker for PDF conversion and Gmail draft creation."""
from PySide6.QtCore import QThread, Signal
import logging
from .draft_creation import create_application_draft


def _is_gmail_draft_missing(exc):
    """Gmail may already have removed a draft outside this app."""
    return getattr(exc, "resp", None) is not None and getattr(exc.resp, "status", None) == 404


class EmailDraftWorker(QThread):
    progress = Signal(str)
    completed = Signal(bool, str)

    def __init__(self, job_id, role, company, recipient, generated_content):
        super().__init__()
        self.arguments = (job_id, role, company, recipient, generated_content)

    def run(self):
        try:
            company = create_application_draft(*self.arguments, self.progress)
            self.completed.emit(True, company)
        except Exception as exc:
            logging.getLogger(__name__).exception("Email draft creation failed for job %s", self.arguments[0])
            self.completed.emit(False, f"{type(exc).__name__}: {exc}")


class GmailActionWorker(QThread):
    completed = Signal(str, bool, str)

    def __init__(self, action, draft_id=None, gmail_id=""):
        super().__init__()
        self.action, self.draft_id, self.gmail_id = action, draft_id, gmail_id

    def run(self):
        try:
            from ...database import EmailDraft, Session
            from .client import GmailClient
            if self.action == "disconnect":
                GmailClient.disconnect()
            elif self.action == "send":
                GmailClient.send_draft(self.gmail_id)
                with Session.begin() as session:
                    draft = session.get(EmailDraft, self.draft_id)
                    if draft:
                        draft.status = "Sent"
                        draft.gmail_draft_id = ""
            elif self.action == "delete":
                if self.gmail_id:
                    try:
                        GmailClient.delete_draft(self.gmail_id)
                    except Exception as exc:
                        if not _is_gmail_draft_missing(exc):
                            raise
                with Session.begin() as session:
                    draft = session.get(EmailDraft, self.draft_id)
                    if draft:
                        session.delete(draft)
            else:
                raise ValueError(f"Unsupported Gmail action: {self.action}")
        except Exception as exc:
            self.completed.emit(self.action, False, f"{type(exc).__name__}: {exc}")
        else:
            self.completed.emit(self.action, True, "")
