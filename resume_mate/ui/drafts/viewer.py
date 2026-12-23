import json
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QDialog,QFileDialog,QHBoxLayout,QMessageBox,QPlainTextEdit,QPushButton,QVBoxLayout
from docx import Document
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from ...database import Draft,Job,Session
from ...settings import resolve_generated_path

class DraftViewer(QDialog):
    def __init__(self,parent,job_id,on_change=None):
        super().__init__(parent);self.on_change=on_change;self.setWindowTitle("Saved drafts");self.resize(850,700)
        self.files = {}
        with Session() as session:self.job=session.scalar(select(Job).options(selectinload(Job.drafts),selectinload(Job.application_questions)).where(Job.id==job_id));self.drafts=sorted(self.job.drafts,key=lambda x:x.version)
        layout=QVBoxLayout(self);details=QPlainTextEdit();details.setReadOnly(True);details.setMaximumHeight(230)
        qa="\n\n".join(f"Question {i}: {item.question}\nAnswer: {item.answer}" for i,item in enumerate(self.job.application_questions,1)) or "No application questions added."
        details.setPlainText(f"Role: {self.job.role}\nCompany: {self.job.company}\nEmail: {self.job.email}\nCover letter: {self.job.cover_letter}\nStatus: {self.job.job_status}\n\nJob description\n{self.job.description}\n\nApplication questions and answers\n{qa}");layout.addWidget(details)
        self.version=QComboBox();self.version.addItems([f"Version {d.version} | {d.created_at:%Y-%m-%d %H:%M}" for d in self.drafts]);layout.addWidget(self.version)
        self.content=QPlainTextEdit();self.content.setReadOnly(True);layout.addWidget(self.content)
        row=QHBoxLayout()
        self.open_resume_button=QPushButton("Open generated resume")
        self.rebuild_resume_button=QPushButton("Rebuild resume from template")
        self.open_cover_button=QPushButton("Open cover letter")
        delete=QPushButton("Delete version")
        row.addWidget(self.open_resume_button);row.addWidget(self.rebuild_resume_button);row.addWidget(self.open_cover_button);row.addWidget(delete);layout.addLayout(row)
        self.open_resume_button.clicked.connect(lambda:self.open_file("resume"))
        self.rebuild_resume_button.clicked.connect(self.rebuild_resume)
        self.open_cover_button.clicked.connect(lambda:self.open_file("cover_letter"))
        delete.clicked.connect(self.delete_version)
        self.version.currentIndexChanged.connect(self.show_version)
        latest_index = len(self.drafts) - 1
        self.version.setCurrentIndex(latest_index)
        self.show_version(latest_index)
    def show_version(self,index):
        if not 0 <= index < len(self.drafts):
            return
        raw = self.drafts[index].content
        try:
            package = json.loads(raw)
            data = package.get("response", package)
            answers = data.get("application_answers", [])
            answer_text = "\n\n".join(
                f"{item.get('question', '')}\n{item.get('answer', '')}" for item in answers
            )
            self.content.setPlainText(
                f"RESUME JSON\n{json.dumps({key: data[key] for key in ('target_role','summary','education','experience','projects','certifications','skills')}, indent=2, ensure_ascii=False)}"
                f"\n\nCOVER LETTER HTML\n{data.get('cover_letter_html', '')}"
                f"\n\nAPPLICATION ANSWERS\n{answer_text}"
            )
            self.files = package.get("files", {})
            self.open_resume_button.setEnabled(bool(self.files.get("resume")))
            self.open_cover_button.setEnabled(bool(self.files.get("cover_letter")))
            self.rebuild_resume_button.setEnabled(True)
        except (ValueError, KeyError, TypeError):
            self.content.setPlainText(raw)
            self.files = {}
            self.open_resume_button.setEnabled(False)
            self.open_cover_button.setEnabled(False)
            self.rebuild_resume_button.setEnabled(False)
    def rebuild_resume(self):
        index = self.version.currentIndex()
        if not 0 <= index < len(self.drafts):
            return
        try:
            package = json.loads(self.drafts[index].content)
            data = package.get("response", package)
            if not isinstance(data, dict) or "target_role" not in data:
                raise ValueError("This saved version does not contain generated resume data.")
            old_path = resolve_generated_path(self.files.get("resume"))
            if old_path is None or not old_path.is_file():
                raise FileNotFoundError("The original resume file is missing, so its output folder cannot be reused.")
            from ...services.documents.resume_word import build_resume
            build_resume(old_path, data)
            QMessageBox.information(self, "Resume rebuilt", f"Resume rebuilt from the current template:\n{old_path}")
            self.open_file("resume")
        except Exception as exc:
            QMessageBox.warning(self, "Could not rebuild resume", str(exc))
    def open_file(self, key):
        path = resolve_generated_path(self.files.get(key))
        if path and path.is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve())))
        elif path:
            QMessageBox.warning(self, "Generated document missing", f"Could not find this file:\n{path}")
    def delete_version(self):
        draft=self.drafts[self.version.currentIndex()]
        if QMessageBox.question(self,"Delete draft",f"Delete version {draft.version}?")==QMessageBox.Yes:
            files = {}
            try:
                package = json.loads(draft.content)
                files = package.get("files", {})
            except (ValueError, TypeError):
                pass
            deleted_paths = []
            for path_value in files.values():
                if not path_value:
                    continue
                path = resolve_generated_path(path_value)
                if path is None:
                    continue
                try:
                    if path.is_file():
                        path.unlink()
                        deleted_paths.append(path)
                except OSError as exc:
                    QMessageBox.warning(self, "File cleanup", f"Could not delete {path}:\n{exc}")
            # Each draft gets a unique timestamped directory. Remove it only if
            # empty after its document files have been deleted.
            if deleted_paths:
                version_dir = deleted_paths[0].parent
                try:
                    version_dir.rmdir()
                except OSError:
                    pass
            with Session.begin() as session:session.delete(session.get(Draft,draft.id))
            if self.on_change:self.on_change()
            self.accept()
