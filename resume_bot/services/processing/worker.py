from PySide6.QtCore import QThread,Signal
from ...database import Job,Session
from ..documents.pipeline import generate_and_build

class JobWorker(QThread):
    completed=Signal(int,str,str)
    def __init__(self, job_id, instruction=""):
        super().__init__()
        self.job_id = job_id
        self.instruction = instruction
    def run(self):
        try:
            with Session() as session:
                output = generate_and_build(session.get(Job, self.job_id), self.instruction)
            self.completed.emit(self.job_id, output, "")
        except Exception as exc:
            # Keep exception type and traceback context so the UI never collapses
            # network failures to an unhelpful one-line message.
            import traceback
            self.completed.emit(
                self.job_id,
                "",
                f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}",
            )
