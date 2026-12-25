from datetime import date, datetime, time
from PySide6.QtWidgets import QComboBox,QDateEdit,QDialog,QDialogButtonBox,QFileDialog,QHBoxLayout,QLabel,QMainWindow,QMessageBox,QPlainTextEdit,QPushButton,QStackedWidget,QVBoxLayout,QWidget,QButtonGroup,QToolButton,QHeaderView,QInputDialog,QProgressDialog
from PySide6.QtCore import QDate,QSize,Qt
from PySide6.QtGui import QIcon
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from ..database import ApplicationQuestion,Draft,Job,Session
from ..services.exports.excel import export_jobs
from ..services.processing.worker import JobWorker
from ..services.gmail.worker import EmailDraftWorker
from ..settings import read_settings
from .jobs.dialog import JobDialog
from .settings.dialog import SettingsDialog
from .email.page import EmailDraftsPage
from .stages import QueueView,ProcessingView,ProcessedView

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle("Resume Mate | Local Job Drafts");self.resize(1120,740);self.workers=[];self.pending=[];self.email_workers=set()
        root=QWidget();layout=QVBoxLayout(root);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        nav=QHBoxLayout()
        nav.setSpacing(16)
        nav.setContentsMargins(12,10,12,10)
        nav.addStretch()
        self.nav_group=QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.page_stack=QStackedWidget()
        self.jobs_page=self.build_jobs_page();self.settings_page=self.build_settings_page();self.email_page=EmailDraftsPage(self)
        self.page_stack.addWidget(self.jobs_page);self.page_stack.addWidget(self.email_page);self.page_stack.addWidget(self.settings_page)
        self.assets=Path(__file__).resolve().parents[2]/"assets";self.nav_buttons={}
        self.setWindowIcon(QIcon(str(self.assets / "resume-mate-transparent.ico")))
        for key,label,index in [("jobs","Jobs",0),("email","Email drafts",1),("settings","Settings",2)]:
            button=QPushButton(label);button.setIconSize(QSize(16,16));button.setCheckable(True);self.nav_group.addButton(button,index);button.clicked.connect(lambda checked=False,i=index:self.page_stack.setCurrentIndex(i));nav.addWidget(button);self.nav_buttons[key]=button
            if index==0:button.setChecked(True)
        self.page_stack.currentChanged.connect(lambda index:self.nav_group.button(index).setChecked(True))
        layout.addLayout(nav)
        layout.addWidget(self.page_stack)
        self.setCentralWidget(root)
        self.icon_variant = "light"
        self.apply_theme(read_settings().get("theme", "System"))
        self.refresh()
    def apply_theme(self,theme):
        from PySide6.QtWidgets import QApplication
        application=QApplication.instance()
        if theme=="Dark":
            icon_variant="dark"
        elif theme=="Light":
            icon_variant="light"
        else:
            hints=application.styleHints()
            scheme=hints.colorScheme() if hasattr(hints,"colorScheme") else Qt.ColorScheme.Unknown
            icon_variant="dark" if scheme==Qt.ColorScheme.Dark else "light"
        self.icon_variant = icon_variant
        for name,button in self.nav_buttons.items():
            icon_file = "email.svg" if name == "email" else f"{name}-{icon_variant}.svg"
            button.setIcon(QIcon(str(self.assets / icon_file)))
        for name, button in getattr(self, "page_actions", []):
            icon_file = "play.svg" if name == "play" else f"{name}-{icon_variant}.svg"
            button.setIcon(QIcon(str(self.assets / icon_file)))
        if theme=="Dark":
            application.setStyleSheet("""QWidget { background:#202124; color:#e8eaed; } QLineEdit,QPlainTextEdit,QComboBox,QDateEdit,QTableWidget { background:#292a2d; color:#e8eaed; border:1px solid #5f6368; selection-background-color:#3b78e7; } QPushButton,QToolButton { background:#303134; color:#e8eaed; border:1px solid #5f6368; border-radius:5px; padding:5px 9px; } QPushButton:hover,QToolButton:hover { background:#3c4043; } QHeaderView::section { background:#303134; color:#e8eaed; padding:5px; border:1px solid #5f6368; } QTabWidget::pane { border:1px solid #5f6368; }""")
        elif theme=="Light":
            application.setStyleSheet("""QWidget { background:#f7f8fa; color:#202124; } QLineEdit,QPlainTextEdit,QComboBox,QDateEdit,QTableWidget { background:white; color:#202124; border:1px solid #c5c8ce; selection-background-color:#cfe2ff; } QPushButton,QToolButton { background:#ffffff; color:#202124; border:1px solid #c5c8ce; border-radius:5px; padding:5px 9px; } QPushButton:hover,QToolButton:hover { background:#e9eef6; } QHeaderView::section { background:#eef1f5; color:#202124; padding:5px; border:1px solid #c5c8ce; }""")
        else:application.setStyleSheet("")
        if hasattr(self, "jobs_table"):
            self.refresh()
    def build_jobs_page(self):
        page=QWidget();layout=QVBoxLayout(page);filters=QHBoxLayout()
        self.stage_filter=QComboBox();self.stage_filter.addItems(["All stages","Queue","Processing","Processed","Email drafted"])
        from PySide6.QtWidgets import QCheckBox, QLineEdit
        self.date_enabled=QCheckBox("Date:")
        self.date_enabled.setChecked(True)
        self.job_date=QDateEdit(calendarPopup=True)
        self.job_date.setDisplayFormat("yyyy-MM-dd")
        self.job_date.setDate(QDate.currentDate())
        self.configure_calendar_arrows(self.job_date)
        self.job_search=QLineEdit()
        self.job_search.setPlaceholderText("Filter by role or company")
        filters.setSpacing(14)
        filters.addWidget(QLabel("Stage:"))
        filters.addWidget(self.stage_filter)
        filters.addWidget(self.date_enabled)
        filters.addWidget(self.job_date)
        filters.addWidget(self.job_search, 1)
        self.stage_filter.currentIndexChanged.connect(self.refresh)
        self.date_enabled.toggled.connect(self.job_date.setEnabled)
        self.date_enabled.toggled.connect(self.refresh)
        self.job_date.dateChanged.connect(self.refresh)
        self.job_search.textChanged.connect(self.refresh)
        layout.addLayout(filters);actions=QHBoxLayout();actions.addStretch();self.page_actions=[]
        for key,label,handler in [("add","Add job",self.add_job),("play","Start queue",self.start_queue),("export","Export Excel",self.export)]:
            button=QPushButton(label);button.clicked.connect(handler);actions.addWidget(button);self.page_actions.append((key,button))
        layout.addLayout(actions);self.tables={}
        self.jobs_table=QueueView();self.jobs_table.stage_name="All stages";self.jobs_table.setHorizontalHeaderLabels(["ID","Role","Company","Email","Job status","Drafts","Added"])
        self.jobs_table.cellDoubleClicked.connect(lambda *_:self.edit_job());self.jobs_table.setColumnCount(9);self.jobs_table.setHorizontalHeaderLabels(["ID","Role","Company","Email","Stage","Job status","Drafts","Added","Actions"]);self.jobs_table.horizontalHeader().setSectionResizeMode(8,QHeaderView.ResizeToContents);layout.addWidget(self.jobs_table)
        return page
    @staticmethod
    def configure_calendar_arrows(date_edit):
        """Use text arrows so calendar navigation remains visible in both themes."""
        calendar = date_edit.calendarWidget()
        arrows = {
            "qt_calendar_prevmonth": "‹",
            "qt_calendar_nextmonth": "›",
        }
        for object_name, glyph in arrows.items():
            button = calendar.findChild(QToolButton, object_name)
            if button is not None:
                button.setIcon(QIcon())
                button.setText(glyph)
                button.setToolTip("Previous month" if "prev" in object_name else "Next month")
        month_button = calendar.findChild(QToolButton, "qt_calendar_monthbutton")
        if month_button is not None:
            # Qt's built-in month button puts its dropdown indicator poorly under
            # the app-wide button stylesheet. Replace its label with plain month
            # text and let the calendar's own click handler keep month selection.
            month_button.setStyleSheet("QToolButton { text-align: center; padding: 0px; }")
            month_button.setMinimumWidth(86)
            month_button.setMaximumWidth(110)
    def build_settings_page(self):
        from .settings.page import SettingsPage
        return SettingsPage(self)
    def reload_settings_page(self):
        """Rebuild the editor from the newly active settings file."""
        from PySide6.QtCore import QTimer

        def replace_page():
            old_page = self.settings_page
            self.page_stack.removeWidget(old_page)
            self.settings_page = self.build_settings_page()
            self.page_stack.addWidget(self.settings_page)
            self.page_stack.setCurrentWidget(self.settings_page)
            old_page.deleteLater()

        QTimer.singleShot(0, replace_page)
    def selected_id(self):
        table=self.jobs_table;rows=table.selectionModel().selectedRows()
        return int(table.item(rows[0].row(),0).text()) if rows else None
    def refresh(self):
        with Session() as session:jobs=session.scalars(select(Job).options(selectinload(Job.drafts)).order_by(Job.created_at.desc())).all()
        stage=self.stage_filter.currentText() if hasattr(self,"stage_filter") else "All stages"
        selected_date=self.job_date.date().toPython() if self.date_enabled.isChecked() else None
        search=self.job_search.text().strip().casefold()
        jobs=[job for job in jobs if (stage=="All stages" or job.stage==stage)
              and (selected_date is None or job.created_at.date()==selected_date)
              and (not search or search in job.role.casefold() or search in job.company.casefold())]
        if hasattr(self,"jobs_table"):
            self.jobs_table.setRowCount(len(jobs))
            from PySide6.QtWidgets import QTableWidgetItem
            for row,job in enumerate(jobs):
                vals=[job.id,job.role,job.company,job.email,"",job.job_status,len(job.drafts),job.created_at.strftime("%Y-%m-%d")]
                for col,value in enumerate(vals):self.jobs_table.setItem(row,col,QTableWidgetItem(str(value)))
                from .stage_control import stage_control
                self.jobs_table.setCellWidget(row,4,stage_control(job.id,job.stage,self.change_stage))
                cell=QWidget();cell_layout=QHBoxLayout(cell);cell_layout.setContentsMargins(2,0,2,0);cell_layout.setSpacing(2)
                for icon_file,tip,handler in [(f"jobs-{self.icon_variant}.svg","View job",self.view_job),(f"edit-{self.icon_variant}.svg","Edit job",self.edit_job),("play.svg","Queue / retry",self.process_selected),(f"repeat-{self.icon_variant}.svg","Regenerate draft",self.regenerate),("email.svg","Create Gmail draft",self.create_email_draft),("gmail.svg","View email drafts",self.show_email_drafts),("delete.svg","Delete job",self.delete_job)]:
                    button=QToolButton()
                    button.setStyleSheet("QToolButton { font-size: 18px; padding: 0px; min-width: 28px; min-height: 28px; }")
                    button.setIcon(QIcon(str(self.assets / icon_file)))
                    button.setIconSize(QSize(18,18))
                    button.setToolTip(tip)
                    button.setEnabled(job.stage != "Processing")
                    button.clicked.connect(lambda checked=False,r=row,fn=handler:self.run_row_action(r,fn))
                    cell_layout.addWidget(button)
                self.jobs_table.setCellWidget(row,8,cell)
                self.jobs_table.setRowHeight(row,42)
            self.jobs_table.resizeColumnsToContents()
        if hasattr(self, "email_page"):
            self.email_page.refresh()
    def change_stage(self,job_id,stage):
        with Session.begin() as session:
            job=session.get(Job,job_id)
            if job is None or job.stage=="Processing":
                return
            job.stage=stage
        self.refresh()
    def run_row_action(self,row,handler):
        self.jobs_table.selectRow(row);handler()
    def process_selected(self):
        job_id=self.selected_id()
        if job_id is None:return
        with Session.begin() as session:
            job=session.get(Job,job_id);job.stage="Queue"
        self.start_queue()
    def add_job(self):
        dialog=JobDialog(self)
        if not dialog.exec():return
        values=dialog.values()
        if not values["role"] or not values["company"]:QMessageBox.warning(self,"Required fields","Role and company are required.");return
        pairs=values.pop("question_items")
        with Session.begin() as session:
            job=Job(**values);job.application_questions=[ApplicationQuestion(position=i,question=q,answer=a) for i,(q,a) in enumerate(pairs)];session.add(job)
        self.refresh()
    def edit_job(self):
        job_id=self.selected_id()
        if job_id is None:return
        with Session() as session:job=session.scalar(select(Job).options(selectinload(Job.application_questions)).where(Job.id==job_id));dialog=JobDialog(self,job)
        if dialog.exec():
            values=dialog.values();pairs=values.pop("question_items")
            with Session.begin() as session:
                job=session.get(Job,job_id)
                for key,value in values.items():setattr(job,key,value)
                job.application_questions=[ApplicationQuestion(position=i,question=q,answer=a) for i,(q,a) in enumerate(pairs)]
            self.refresh()
    def delete_job(self):
        job_id=self.selected_id()
        if job_id is not None and QMessageBox.question(self,"Delete job","Delete this job and its saved drafts?")==QMessageBox.Yes:
            with Session.begin() as session:session.delete(session.get(Job,job_id))
            self.refresh()
    def open_settings(self):self.page_stack.setCurrentIndex(2)
    def start_queue(self):
        with Session.begin() as session:self.pending=list(session.scalars(select(Job.id).where(Job.stage=="Queue").order_by(Job.created_at)))
        if not self.pending:QMessageBox.information(self,"Queue","There are no queued jobs.");return
        self.process_next()
    def process_next(self):
        if not self.pending:self.refresh();return
        job_id=self.pending.pop(0)
        with Session.begin() as session:
            job=session.get(Job,job_id);job.stage="Processing";job.job_status="Processing..."
        self.refresh()
        worker=JobWorker(job_id)
        self.workers.append(worker)
        worker.progress.connect(self.on_processing_progress)
        worker.completed.connect(self.on_processed)
        worker.start()
    def on_processing_progress(self, job_id, key_number, attempt_number):
        with Session.begin() as session:
            job = session.get(Job, job_id)
            if job is not None and job.stage == "Processing":
                job.job_status = f"Processing [{key_number}]-[{attempt_number}]"
        self.refresh()
    def on_processed(self,job_id,content,error):
        with Session.begin() as session:
            job=session.get(Job,job_id)
            if error:
                job.stage="Queue";job.job_status=f"Error: {error}"
            else:
                job.drafts.append(Draft(version=max((draft.version for draft in job.drafts),default=0)+1,content=content))
                job.stage="Processed";job.job_status="Draft ready"
        self.refresh()
        if self.pending:self.process_next()
    def regenerate(self):
        job_id=self.selected_id()
        if job_id is None:return
        with Session() as session:job=session.scalar(select(Job).options(selectinload(Job.drafts)).where(Job.id==job_id));drafts=sorted(job.drafts,key=lambda x:x.version)
        if not drafts:
            QMessageBox.information(self, "Regenerate draft", "This job has no saved draft yet. Use Start queue to generate its first draft.")
            return
        dialog=QDialog(self)
        dialog.setWindowTitle("Regenerate draft")
        layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel("Base this regeneration on version:"))
        base_version=QComboBox()
        if drafts:
            base_version.addItems([f"Version {draft.version} | {draft.created_at:%Y-%m-%d %H:%M}" for draft in drafts])
            base_version.setCurrentIndex(len(drafts)-1)
        else:
            base_version.addItem("No existing version")
            base_version.setEnabled(False)
        layout.addWidget(base_version)
        layout.addWidget(QLabel("Optional instruction for the specific change:"))
        instruction=QPlainTextEdit()
        layout.addWidget(instruction)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
        if not dialog.exec():return
        text=instruction.toPlainText().strip()
        if drafts:
            import json
            selected = drafts[base_version.currentIndex()]
            try:
                package = json.loads(selected.content)
                base_content = json.dumps(package.get("response", package), ensure_ascii=False, indent=2)
            except (ValueError, TypeError):
                base_content = selected.content
            text=(f"Base the new draft on saved version {selected.version}.\n"
                  f"Existing structured draft:\n{base_content}\n\n"
                  f"Change request: {text or 'Improve the draft using job details.'}\n"
                  "Preserve all sections not mentioned in the change request.")
        with Session.begin() as session:session.get(Job,job_id).stage="Processing"
        self.refresh()
        worker = JobWorker(job_id, text)
        self.workers.append(worker)
        worker.progress.connect(self.on_processing_progress)
        worker.completed.connect(self.on_processed)
        worker.start()
    def view_job(self):
        job_id = self.selected_id()
        if job_id is not None:
            from .jobs.viewer import JobViewer
            JobViewer(self, job_id, self.refresh).exec()

    def create_email_draft(self):
        if any(worker.isRunning() for worker in self.email_workers):
            QMessageBox.information(self, "Email draft", "An email draft is already being created.")
            return
        job_id = self.selected_id()
        if job_id is None:
            return
        with Session() as session:
            job = session.scalar(select(Job).options(selectinload(Job.drafts)).where(Job.id == job_id))
            if not job.email:
                QMessageBox.warning(self, "Recipient required", "Edit the job and add the recipient email first.")
                return
            drafts = sorted(job.drafts, key=lambda draft: draft.version)
            if not drafts:
                QMessageBox.information(self, "Draft required", "Generate a resume and cover letter before creating an email.")
                return
            version_labels = [f"Version {draft.version} | {draft.created_at:%Y-%m-%d %H:%M}" for draft in drafts]
            selected, accepted = QInputDialog.getItem(self, "Choose generated version", "Use this saved draft version:", version_labels, len(version_labels) - 1, False)
            if not accepted:
                return
            generated_content = drafts[version_labels.index(selected)].content
            recipient = job.email
            company = job.company
            role = job.role
        # Older drafts contain absolute paths from before the output folder was
        # moved. Normalize any paths that can be found under the current folder
        # before handing the package to the Gmail worker.
        import json
        from ..settings import resolve_generated_path
        try:
            package = json.loads(generated_content)
            files = package.get("files", {})
            for key, saved_path in list(files.items()):
                resolved = resolve_generated_path(saved_path)
                if resolved and resolved.is_file():
                    files[key] = str(resolved)
            generated_content = json.dumps(package, ensure_ascii=False)
        except (ValueError, TypeError):
            pass
        self.email_progress = QProgressDialog("Preparing Gmail draft…", "", 0, 0, self)
        self.email_progress.setWindowTitle("Creating email draft")
        self.email_progress.setCancelButton(None)
        self.email_progress.setWindowModality(Qt.WindowModal)
        self.email_progress.setMinimumDuration(0)
        worker = EmailDraftWorker(job_id, role, company, recipient, generated_content)
        self.email_workers.add(worker)
        worker.progress.connect(self.email_progress.setLabelText)
        worker.completed.connect(self.on_email_draft_created)
        worker.finished.connect(lambda current=worker: self.release_email_worker(current))
        worker.start()

    def release_email_worker(self, worker):
        self.email_workers.discard(worker)
        worker.deleteLater()
    def on_email_draft_created(self, success, result):
        self.email_progress.close()
        if not success:
            QMessageBox.critical(self, "Could not create Gmail draft", result)
            return
        self.refresh()
        self.page_stack.setCurrentIndex(1)
        QMessageBox.information(self, "Email draft created", f"Gmail draft created for {result}. Review it in the Email drafts page.")
    def show_email_drafts(self):
        self.page_stack.setCurrentIndex(1)
        self.email_page.filter_status.setCurrentText("All statuses")
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,"Export jobs to Excel","jobs.xlsx","Excel workbook (*.xlsx)")
        if path:export_jobs(path);QMessageBox.information(self,"Export","Excel export saved.")
