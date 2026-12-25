import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from resume_mate.models import Base, EmailDraft, Job
from resume_mate.services.gmail import draft_creation


class EmailStageTests(unittest.TestCase):
    def test_stage_changes_only_after_gmail_draft_created(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        session_factory = sessionmaker(engine, expire_on_commit=False)
        with session_factory.begin() as session:
            session.add(Job(role="Analyst", company="Example", stage="Processed"))
        with session_factory() as session:
            job_id = session.scalar(select(Job.id))
        with tempfile.TemporaryDirectory() as directory:
            resume = Path(directory) / "resume.docx"
            resume.write_bytes(b"resume")
            content = json.dumps({"response": {"cover_letter_html": "<p>Hello</p>"}, "files": {"resume": str(resume)}})
            with patch.object(draft_creation, "Session", session_factory), \
                 patch.object(draft_creation, "resume_pdf_path", return_value=resume.with_suffix(".pdf")), \
                 patch.object(draft_creation.GmailClient, "create_draft", return_value="draft-id"):
                draft_creation.create_application_draft(job_id, "Analyst", "Example", "recipient@example.com", content, MagicMock())
        with session_factory() as session:
            self.assertEqual(session.get(Job, job_id).stage, "Email drafted")
            self.assertEqual(session.scalar(select(EmailDraft)).gmail_draft_id, "draft-id")
