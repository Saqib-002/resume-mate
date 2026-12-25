import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from resume_mate.services.documents import pdf


class PdfConversionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "resume.docx"
        self.source.write_bytes(b"docx")

    def test_success_and_cache(self):
        def convert(command, **kwargs):
            Path(command[-2]).write_bytes(b"%PDF")
            Path(command[-1]).write_text(json.dumps({"success": True}), encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)

        with patch.object(pdf.subprocess, "run", side_effect=convert) as run:
            target = pdf.resume_pdf_path(self.source)
            self.assertEqual(target.read_bytes(), b"%PDF")
            self.assertEqual(pdf.resume_pdf_path(self.source), target)
            run.assert_called_once()

    def test_original_error_is_reported(self):
        def fail(command, **kwargs):
            Path(command[-1]).write_text(
                json.dumps({"success": False, "error": "Word unavailable"}), encoding="utf-8"
            )
            return subprocess.CompletedProcess(command, 0)

        with patch.object(pdf.subprocess, "run", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "Word unavailable"):
                pdf.resume_pdf_path(self.source)
        self.assertFalse(self.source.with_suffix(".pdf").exists())

    def test_timeout(self):
        with patch.object(pdf.subprocess, "run", side_effect=subprocess.TimeoutExpired("converter", 90)):
            with self.assertRaisesRegex(RuntimeError, "90 seconds"):
                pdf.resume_pdf_path(self.source)


if __name__ == "__main__":
    unittest.main()
