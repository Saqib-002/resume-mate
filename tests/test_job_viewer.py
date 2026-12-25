import json
import os
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QGroupBox, QPlainTextEdit
from resume_mate.ui.jobs.dialog import JobDialog
from resume_mate.ui.jobs.viewer import JobViewer


class JobViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.questions = [SimpleNamespace(question="Tools?\nSQL\nPython", answer="old context"),
                          SimpleNamespace(question="Name", answer="")]

    def test_edit_has_only_question_inputs_and_preserves_existing_context(self):
        job = SimpleNamespace(role="Analyst", company="Example", email="", cover_letter="No",
                              job_status="New", description="", application_questions=self.questions)
        dialog = JobDialog(job=job)
        self.assertEqual(dialog.values()["question_items"], [("Tools?\nSQL\nPython", "old context"), ("Name", "")])
        self.assertTrue(all("answer" not in row for row in dialog.question_rows))
        dialog.close()

    def test_view_has_separate_question_cards(self):
        draft = SimpleNamespace(version=1, created_at=datetime.now(), content=json.dumps({"response": {
            "summary": "Example", "application_answers": [{"question": "Name", "answer": "Candidate"}]}}))
        job = SimpleNamespace(role="Analyst", company="Example", email="", cover_letter="No",
                              job_status="New", description="", application_questions=self.questions, drafts=[draft])
        session = MagicMock()
        session.scalar.return_value = job
        with patch("resume_mate.ui.jobs.viewer.Session") as factory:
            factory.return_value.__enter__.return_value = session
            viewer = JobViewer(None, 1)
        cards = viewer.findChildren(QGroupBox)
        self.assertEqual([card.title() for card in cards], ["Question 1", "Question 2"])
        self.assertIn("Candidate", [field.toPlainText() for field in cards[1].findChildren(QPlainTextEdit)])
        viewer.close()


if __name__ == "__main__":
    unittest.main()
