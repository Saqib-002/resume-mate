"""Email draft list, status filtering, and per-row actions."""
from pathlib import Path
from PySide6.QtCore import QDate, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QCheckBox, QComboBox, QDateEdit, QHBoxLayout, QLabel, QMessageBox, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from ...database import EmailDraft, Job, Session
from ..stage_control import stage_control


class EmailDraftsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.assets = Path(__file__).resolve().parents[3] / "assets"
        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        filters.addWidget(QLabel("Status:"))
        self.filter_status = QComboBox()
        self.filter_status.addItems(["Unsent", "All statuses", "Sent"])
        filters.addWidget(self.filter_status)
        self.date_enabled = QCheckBox("Date:")
        self.date_enabled.setChecked(True)
        self.draft_date = QDateEdit(calendarPopup=True)
        self.draft_date.setDisplayFormat("yyyy-MM-dd")
        self.draft_date.setDate(QDate.currentDate())
        self.applied_date = QLabel()
        filters.addWidget(self.date_enabled)
        filters.addWidget(self.draft_date)
        filters.addWidget(self.applied_date)
        filters.addStretch()
        layout.addLayout(filters)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["ID", "To", "Subject", "Job", "Stage", "Status", "Created", "Actions"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)
        self.filter_status.currentIndexChanged.connect(self.refresh)
        self.date_enabled.toggled.connect(self.draft_date.setEnabled)
        self.date_enabled.toggled.connect(self.refresh)
        self.draft_date.dateChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        with Session() as session:
            drafts = session.scalars(select(EmailDraft).options(selectinload(EmailDraft.job)).order_by(EmailDraft.created_at.desc())).all()
            rows = [(draft, draft.job.company if draft.job else draft.job_company,
                     draft.job.stage if draft.job else None) for draft in drafts]
        mode = self.filter_status.currentText()
        selected_date = self.draft_date.date().toPython() if self.date_enabled.isChecked() else None
        self.applied_date.setText(f"Applied: {selected_date.isoformat()}" if selected_date else "Applied: All dates")
        rows = [(draft, company, stage) for draft, company, stage in rows
                if (mode == "All statuses" or (mode == "Sent") == (draft.status == "Sent"))
                and (selected_date is None or draft.created_at.date() == selected_date)]
        self.table.setRowCount(len(rows))
        for row, (draft, company, stage) in enumerate(rows):
            for col, value in enumerate((draft.id, draft.recipient, draft.subject, company, "", draft.status, draft.created_at.strftime("%Y-%m-%d %H:%M"))):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
            if stage is not None:
                self.table.setCellWidget(row, 4, stage_control(draft.job_id, stage, self.change_stage))
            else:
                self.table.setItem(row, 4, QTableWidgetItem("Job deleted"))
            cell = QWidget()
            actions = QHBoxLayout(cell)
            actions.setContentsMargins(2, 0, 2, 0)
            actions.setSpacing(2)
            if draft.status != "Sent":
                self._add_action(actions, "send.svg", "Send email", lambda checked=False, draft_id=draft.id: self.send_draft(draft_id))
            self._add_action(actions, "delete.svg", "Delete email draft", lambda checked=False, draft_id=draft.id: self.delete_draft(draft_id))
            self._add_action(actions, "email.svg", "View email", lambda checked=False, draft_id=draft.id: self.view_email(draft_id))
            self._add_action(actions, self._job_icon(), "View related job", lambda checked=False, draft_id=draft.id: self.view_job(draft_id))
            self.table.setCellWidget(row, 7, cell)
            self.table.setRowHeight(row, 40)
        self.table.resizeColumnsToContents()

    def change_stage(self, job_id, stage):
        with Session.begin() as session:
            job = session.get(Job, job_id)
            if job is None or job.stage == "Processing":
                return
            job.stage = stage
        self.refresh()
        parent = self.parent()
        while parent and not hasattr(parent, "jobs_table"):
            parent = parent.parent()
        if parent:
            parent.refresh()

    def _add_action(self, layout, icon, tip, handler):
        button = QToolButton()
        button.setIcon(QIcon(str(self.assets / icon)))
        button.setIconSize(QSize(18, 18))
        button.setToolTip(tip)
        button.setStyleSheet("QToolButton { padding: 0px; min-width: 28px; min-height: 28px; }")
        button.clicked.connect(handler)
        layout.addWidget(button)

    def _job_icon(self):
        parent = self.parent()
        while parent and not hasattr(parent, "icon_variant"):
            parent = parent.parent()
        variant = getattr(parent, "icon_variant", "light")
        return f"jobs-{variant}.svg"

    def send_draft(self, draft_id):
        if QMessageBox.question(self, "Send email", "Send this email now from your connected Google account?") != QMessageBox.Yes:
            return
        self._start_gmail_action("send", draft_id)

    def delete_draft(self, draft_id):
        if QMessageBox.question(
            self,
            "Delete email draft",
            "Delete this email draft from Resume Mate and Gmail?",
        ) != QMessageBox.Yes:
            return
        self._start_gmail_action("delete", draft_id)

    def _start_gmail_action(self, action, draft_id):
        with Session() as session:
            draft = session.get(EmailDraft, draft_id)
            if draft is None:
                return
            gmail_id = draft.gmail_draft_id
        from ...services.gmail.worker import GmailActionWorker
        worker = GmailActionWorker(action, draft_id, gmail_id)
        worker.completed.connect(self._gmail_action_finished)
        self._gmail_workers = getattr(self, "_gmail_workers", [])
        self._gmail_workers.append(worker)
        worker.finished.connect(lambda current=worker: self._release_worker(current))
        worker.start()

    def _release_worker(self, worker):
        if worker in self._gmail_workers:
            self._gmail_workers.remove(worker)

    def _gmail_action_finished(self, action, success, message):
        if not success:
            QMessageBox.critical(self, f"{action.title()} failed", message)
            return
        self.refresh()

    def view_email(self, draft_id):
        with Session() as session:
            draft = session.get(EmailDraft, draft_id)
            if draft is None:
                QMessageBox.information(self, "Email", "This email draft no longer exists.")
                return
            subject, recipient, body, status, resume_path = draft.subject, draft.recipient, draft.body_html, draft.status, draft.resume_path
        box = QMessageBox(self)
        box.setWindowTitle("Email")
        box.setTextFormat(Qt.RichText)
        box.setText(f"<b>To:</b> {recipient}<br><b>Subject:</b> {subject}<br><b>Status:</b> {status}<hr>{body}")
        open_resume = box.addButton("Open attached PDF", QMessageBox.ActionRole)
        box.exec()
        if box.clickedButton() is open_resume:
            from .file_actions import open_generated_file
            open_generated_file(self, resume_path, "PDF resume")

    def view_job(self, draft_id):
        from ...database import Job
        with Session() as session:
            draft = session.get(EmailDraft, draft_id)
            if draft is None:
                QMessageBox.information(self, "Related job", "This email draft no longer exists.")
                return
            job = session.get(Job, draft.job_id) if draft.job_id else None
            related_job_id = job.id if job else None
            if job:
                details = f"Role: {job.role}\nCompany: {job.company}\nEmail: {job.email}\nJob status: {job.job_status}\nCreated: {job.created_at:%Y-%m-%d %H:%M}\n\nJob description:\n{job.description}"
                with Session() as draft_session:
                    from ...database import Draft
                    latest = draft_session.scalar(select(Draft).where(Draft.job_id == job.id).order_by(Draft.version.desc()).limit(1))
                    resume_path = ""
                    if latest:
                        import json
                        try:
                            resume_path = json.loads(latest.content).get("files", {}).get("resume", "")
                        except (ValueError, TypeError):
                            resume_path = ""
            elif draft.job_role or draft.job_company:
                details = f"Role: {draft.job_role}\nCompany: {draft.job_company}\nRecipient: {draft.recipient}\n\nThe original job record has been deleted."
                resume_path = draft.resume_path
            else:
                details = "This email's job record no longer exists and no job details were saved with the email."
                resume_path = draft.resume_path
        box = QMessageBox(self)
        box.setWindowTitle("Related job")
        box.setText(details)
        open_resume = box.addButton("Open generated resume in Word", QMessageBox.ActionRole)
        view_questions = box.addButton("View job and questions", QMessageBox.ActionRole) if related_job_id else None
        box.addButton(QMessageBox.Close)
        box.exec()
        if box.clickedButton() is open_resume:
            from .file_actions import open_generated_file
            open_generated_file(self, resume_path, "generated resume")
        elif view_questions is not None and box.clickedButton() is view_questions:
            from ..jobs.viewer import JobViewer
            JobViewer(self, related_job_id).exec()
