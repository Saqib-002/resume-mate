from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget

class JobDialog(QDialog):
    def __init__(self, parent=None, job=None):
        super().__init__(parent); self.setWindowTitle("Edit job" if job else "Add job"); self.resize(650,650)
        form=QFormLayout(self); self.role=QLineEdit(job.role if job else ""); self.company=QLineEdit(job.company if job else "")
        self.email=QLineEdit(job.email if job else ""); self.cover=QComboBox(); self.cover.addItems(["No","Yes"]); self.cover.setCurrentText(job.cover_letter if job else "No")
        self.status=QLineEdit(job.job_status if job else "Not applied"); self.description=QPlainTextEdit(job.description if job else "")
        for label,widget in [("Role",self.role),("Company",self.company),("Email",self.email),("Cover letter",self.cover),("Job status",self.status),("Job description",self.description)]:form.addRow(label,widget)
        self.question_rows=[]; self.question_container=QWidget(); self.question_layout=QVBoxLayout(self.question_container); self.question_layout.setContentsMargins(0,0,0,0)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumHeight(150); scroll.setWidget(self.question_container); form.addRow("Application questions",scroll)
        add=QPushButton("+ Add question"); add.clicked.connect(lambda:self.add_question()); form.addRow("",add)
        for item in (list(job.application_questions) if job else []):self.add_question(item.question,item.answer)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
    def add_question(self,question="",answer=""):
        box=QWidget(); layout=QVBoxLayout(box); layout.setContentsMargins(4,4,4,8); top=QHBoxLayout(); title=QLabel(); remove=QPushButton("Remove"); top.addWidget(title); top.addStretch(); top.addWidget(remove)
        q=QLineEdit(question); q.setPlaceholderText("Enter the application question"); a=QPlainTextEdit(answer); a.setPlaceholderText("Answer or context (optional)"); a.setMaximumHeight(90)
        layout.addLayout(top); layout.addWidget(q); layout.addWidget(a); self.question_layout.addWidget(box); row={"widget":box,"title":title,"question":q,"answer":a}; self.question_rows.append(row)
        remove.clicked.connect(lambda:self.remove_question(row)); self._renumber()
    def remove_question(self,row):
        self.question_rows.remove(row); row["widget"].deleteLater(); self._renumber()
    def _renumber(self):
        for index,row in enumerate(self.question_rows,1):row["title"].setText(f"Question {index}")
    def values(self):
        pairs=[(r["question"].text().strip(),r["answer"].toPlainText().strip()) for r in self.question_rows if r["question"].text().strip()]
        return dict(role=self.role.text().strip(),company=self.company.text().strip(),email=self.email.text().strip(),cover_letter=self.cover.currentText(),job_status=self.status.text().strip(),description=self.description.toPlainText(),question_items=pairs)
