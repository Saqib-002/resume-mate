import os
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QDate
from PySide6.QtWidgets import QApplication
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from resume_mate.models import Base, EmailDraft, Job
from resume_mate.ui.email.page import EmailDraftsPage
from resume_mate.ui.main_window import MainWindow
from resume_mate.ui.stage_control import stage_control


class TableFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(self.engine)
        now = datetime.now()
        with self.sessions.begin() as session:
            job = Job(role="Analyst", company="Example", stage="Processed")
            session.add(job)
            session.flush()
            for created in (now, now - timedelta(days=1)):
                session.add(EmailDraft(job_id=job.id, recipient="a@example.com",
                                       subject="Application", body_html="Hello", created_at=created))

    def test_email_date_and_stage(self):
        with patch("resume_mate.ui.email.page.Session", self.sessions):
            page = EmailDraftsPage()
            self.assertEqual(page.table.rowCount(), 1)
            self.assertIn(QDate.currentDate().toString("yyyy-MM-dd"), page.applied_date.text())
            page.draft_date.setDate(QDate.currentDate().addDays(-1))
            self.assertEqual(page.table.rowCount(), 1)
            page.date_enabled.setChecked(False)
            self.assertEqual(page.table.rowCount(), 2)
            self.assertEqual(page.applied_date.text(), "Applied: All dates")
            page.table.cellWidget(0, 4).setCurrentText("Queue")
            with self.sessions() as session:
                self.assertEqual(session.query(Job).one().stage, "Queue")
            self.assertEqual(page.table.cellWidget(1, 4).currentText(), "Queue")
            page.close()

    def test_processing_control_is_locked(self):
        control = stage_control(1, "Processing", lambda *_: self.fail("Unexpected change"))
        self.assertFalse(control.isEnabled())
        control.close()

    def test_jobs_search_date_and_stage(self):
        with self.sessions.begin() as session:
            session.add(Job(role="Engineer", company="Other", created_at=datetime.now() - timedelta(days=1)))
        with patch("resume_mate.ui.main_window.Session", self.sessions), \
             patch("resume_mate.ui.email.page.Session", self.sessions), \
             patch("resume_mate.ui.main_window.read_settings", return_value={}):
            window = MainWindow()
            self.assertEqual(window.jobs_table.rowCount(), 1)
            window.date_enabled.setChecked(False)
            self.assertEqual(window.jobs_table.rowCount(), 2)
            window.job_search.setText("OTHER")
            self.assertEqual(window.jobs_table.rowCount(), 1)
            self.assertEqual(window.jobs_table.item(0, 1).text(), "Engineer")
            window.job_search.setText("analyst")
            self.assertEqual(window.jobs_table.item(0, 1).text(), "Analyst")
            window.jobs_table.cellWidget(0, 4).setCurrentText("Queue")
            with self.sessions() as session:
                self.assertEqual(session.query(Job).filter_by(role="Analyst").one().stage, "Queue")
            window.close()


if __name__ == "__main__":
    unittest.main()
