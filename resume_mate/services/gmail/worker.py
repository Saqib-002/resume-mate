"""Background worker for PDF conversion and Gmail draft creation."""
from PySide6.QtCore import QThread, Signal
from .draft_creation import create_application_draft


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
            self.completed.emit(False, f"{type(exc).__name__}: {exc}")
