from PySide6.QtWidgets import QHBoxLayout, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from ...database import EmailDraft, Session

class EmailDraftsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "To", "Subject", "Job", "Status", "Created"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)
        buttons = QHBoxLayout()
        self.send_button = QPushButton("Send selected")
        self.delete_button = QPushButton("Delete selected")
        buttons.addWidget(self.send_button)
        buttons.addWidget(self.delete_button)
        layout.addLayout(buttons)
        self.send_button.clicked.connect(self.send_selected)
        self.delete_button.clicked.connect(self.delete_selected)
        self.refresh()
    def refresh(self):
        with Session() as session:
            drafts = session.scalars(select(EmailDraft).options(selectinload(EmailDraft.job)).order_by(EmailDraft.created_at.desc())).all()
            rows = [(draft.id, draft.recipient, draft.subject, draft.job.company, draft.status, draft.created_at.strftime("%Y-%m-%d %H:%M")) for draft in drafts]
        self.table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.table.resizeColumnsToContents()
    def selected_id(self):
        rows = self.table.selectionModel().selectedRows()
        return int(self.table.item(rows[0].row(), 0).text()) if rows else None
    def send_selected(self):
        draft_id = self.selected_id()
        if draft_id is None:
            return
        if QMessageBox.question(self, "Send email", "Send this email now from your connected Google account?") != QMessageBox.Yes:
            return
        from ...services.gmail.client import GmailClient
        try:
            with Session() as session:
                draft = session.get(EmailDraft, draft_id)
                gmail_id = draft.gmail_draft_id
            GmailClient.send_draft(gmail_id)
            with Session.begin() as session:
                draft = session.get(EmailDraft, draft_id)
                draft.status = "Sent"
                draft.gmail_draft_id = ""
        except Exception as exc:
            QMessageBox.critical(self, "Send failed", str(exc))
            return
        self.refresh()
    def delete_selected(self):
        draft_id = self.selected_id()
        if draft_id is None:
            return
        from ...services.gmail.client import GmailClient
        try:
            with Session() as session:
                draft = session.get(EmailDraft, draft_id)
                gmail_id = draft.gmail_draft_id
            if gmail_id:
                GmailClient.delete_draft(gmail_id)
            with Session.begin() as session:
                session.delete(session.get(EmailDraft, draft_id))
        except Exception as exc:
            QMessageBox.critical(self, "Delete failed", str(exc))
            return
        self.refresh()
