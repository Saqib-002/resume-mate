"""Job details, saved versions, documents and application answers."""
import json

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout,
                               QLabel, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
                               QTabWidget, QTextBrowser, QVBoxLayout, QWidget)
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ...database import Draft, Job, Session
from ...settings import resolve_generated_path


class JobViewer(QDialog):
    def __init__(self, parent, job_id, on_change=None):
        super().__init__(parent)
        self.on_change = on_change
        self.setWindowTitle("View job")
        self.resize(850, 680)
        self.files = {}
        with Session() as session:
            job = session.scalar(select(Job).options(selectinload(Job.drafts),
                selectinload(Job.application_questions)).where(Job.id == job_id))
            self.drafts = sorted(job.drafts, key=lambda draft: draft.version) if job else []
            self.questions = [item.question for item in job.application_questions] if job else []
            details = (f"Role: {job.role}\nCompany: {job.company}\nEmail: {job.email}\n"
                       f"Status: {job.job_status}\nCover letter requested: {job.cover_letter}\n\n"
                       f"Job description\n{job.description}") if job else "Job no longer exists."

        layout = QVBoxLayout(self)
        version_row = QHBoxLayout()
        version_row.addWidget(QLabel("Saved version"))
        self.version = QComboBox()
        self.version.addItems([f"Version {d.version} | {d.created_at:%Y-%m-%d %H:%M}" for d in self.drafts])
        self.version.setEnabled(bool(self.drafts))
        version_row.addWidget(self.version, 1)
        self.delete = QPushButton("Delete version")
        version_row.addWidget(self.delete)
        layout.addLayout(version_row)
        tabs = QTabWidget()
        layout.addWidget(tabs)
        detail_panel = QPlainTextEdit()
        detail_panel.setReadOnly(True)
        detail_panel.setPlainText(details)
        tabs.addTab(detail_panel, "Job details")

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        question_body = QWidget()
        self.question_layout = QVBoxLayout(question_body)
        scroll.setWidget(question_body)
        tabs.addTab(scroll, "Questions and answers")

        resume_tab = QWidget()
        resume_layout = QVBoxLayout(resume_tab)
        self.resume_content = QPlainTextEdit()
        self.resume_content.setReadOnly(True)
        resume_layout.addWidget(self.resume_content)
        actions = QHBoxLayout()
        self.open_resume = QPushButton("Open generated resume")
        self.rebuild = QPushButton("Rebuild resume from template")
        for button in (self.open_resume, self.rebuild):
            actions.addWidget(button)
        resume_layout.addLayout(actions)
        tabs.addTab(resume_tab, "Resume")
        self.open_resume.clicked.connect(lambda: self.open_file("resume"))
        self.rebuild.clicked.connect(self.rebuild_resume)
        self.delete.clicked.connect(self.delete_version)

        cover_tab = QWidget()
        cover_layout = QVBoxLayout(cover_tab)
        self.letter = QTextBrowser()
        self.letter.setOpenExternalLinks(False)
        cover_layout.addWidget(self.letter)
        self.open_cover = QPushButton("Open cover letter")
        self.open_cover.clicked.connect(lambda: self.open_file("cover_letter"))
        cover_layout.addWidget(self.open_cover)
        tabs.addTab(cover_tab, "Cover letter")

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.version.currentIndexChanged.connect(self.show_version)
        self.version.setCurrentIndex(len(self.drafts) - 1)
        self.show_version(self.version.currentIndex())

    def show_version(self, index):
        self.files = {}
        data = {}
        if 0 <= index < len(self.drafts):
            raw = self.drafts[index].content
            try:
                package = json.loads(raw)
                data = package.get("response", package)
                self.files = package.get("files", {})
                if not isinstance(data, dict) or not isinstance(self.files, dict):
                    raise ValueError("Invalid saved version")
            except (ValueError, TypeError, AttributeError):
                data, self.files = {}, {}
            resume_keys = ("target_role", "summary", "education", "experience", "projects", "certifications", "skills")
            self.resume_content.setPlainText(json.dumps({k: data[k] for k in resume_keys if k in data}, indent=2, ensure_ascii=False) if data else raw)
        else:
            self.resume_content.setPlainText("No saved versions yet.")
        self.open_resume.setEnabled(bool(self.files.get("resume")))
        self.rebuild.setEnabled(bool(self.files.get("resume") and data.get("target_role")))
        self.open_cover.setEnabled(bool(self.files.get("cover_letter")))
        self.delete.setEnabled(0 <= index < len(self.drafts))
        cover = data.get("cover_letter_html", "")
        if cover:
            self.letter.setHtml(cover)
        else:
            self.letter.setPlainText("No generated cover letter available.")
        while self.question_layout.count():
            item = self.question_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        answers = data.get("application_answers", [])
        remaining = [a for a in answers if isinstance(a, dict)] if isinstance(answers, list) else []
        entries = []
        for question in self.questions:
            match = next((a for a in remaining if str(a.get("question", "")).strip() == question.strip()), None)
            entries.append((question, match.get("answer", "") if match else ""))
            if match is not None:
                remaining.remove(match)
        entries.extend((str(a.get("question", "")), a.get("answer", "")) for a in remaining)
        for number, (question, generated_answer) in enumerate(entries, 1):
            card = QGroupBox(f"Question {number}")
            card_layout = QVBoxLayout(card)
            label = QLabel(question)
            label.setTextFormat(Qt.PlainText)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            card_layout.addWidget(label)
            answer = QLabel("Answer")
            card_layout.addWidget(answer)
            answer_text = QPlainTextEdit()
            answer_text.setReadOnly(True)
            answer_text.setMaximumHeight(100)
            answer_text.setPlainText(str(generated_answer or "No generated answer for this version."))
            card_layout.addWidget(answer_text)
            self.question_layout.addWidget(card)
        if not entries:
            self.question_layout.addWidget(QLabel("No application questions added."))
        self.question_layout.addStretch()

    def open_file(self, key):
        path = resolve_generated_path(self.files.get(key))
        if path and path.is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))
        elif path:
            QMessageBox.warning(self, "Generated document missing", f"Could not find this file:\n{path}")

    def rebuild_resume(self):
        index = self.version.currentIndex()
        if not 0 <= index < len(self.drafts):
            return
        try:
            package = json.loads(self.drafts[index].content)
            data = package.get("response", package)
            path = resolve_generated_path(self.files.get("resume"))
            if path is None or not path.is_file():
                raise FileNotFoundError("The original resume file is missing.")
            from ...services.documents.resume_word import build_resume
            build_resume(path, data)
            QMessageBox.information(self, "Resume rebuilt", f"Resume rebuilt from the current template:\n{path}")
            self.open_file("resume")
        except Exception as exc:
            QMessageBox.warning(self, "Could not rebuild resume", str(exc))

    def delete_version(self):
        index = self.version.currentIndex()
        if not 0 <= index < len(self.drafts):
            return
        draft = self.drafts[index]
        if QMessageBox.question(self, "Delete draft", f"Delete version {draft.version}?") != QMessageBox.Yes:
            return
        try:
            files = json.loads(draft.content).get("files", {})
        except (ValueError, TypeError, AttributeError):
            files = {}
        deleted_paths = []
        for value in files.values():
            path = resolve_generated_path(value)
            if path and path.is_file():
                try:
                    path.unlink()
                    deleted_paths.append(path)
                except OSError as exc:
                    QMessageBox.warning(self, "File cleanup", f"Could not delete {path}:\n{exc}")
        if deleted_paths:
            try:
                deleted_paths[0].parent.rmdir()
            except OSError:
                pass
        with Session.begin() as session:
            session.delete(session.get(Draft, draft.id))
        if self.on_change:
            self.on_change()
        self.accept()
