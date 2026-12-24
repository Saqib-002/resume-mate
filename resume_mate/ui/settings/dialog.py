from pathlib import Path
import json
from PySide6.QtCore import QSize, QThread, Signal, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QFormLayout, QTabWidget, QWidget, QFileDialog, QPlainTextEdit, QToolButton, QComboBox, QSpinBox, QCheckBox, QGridLayout, QScrollArea, QDoubleSpinBox
from ...services.credentials import KeyStore
from ...settings import activate_settings_file, current_settings_path, database_path, load_settings_file, output_directory, read_settings, validated_settings, write_settings
from ...services.generation.prompt_templates import GENERATION_PROMPT, REGENERATION_PROMPT, AVAILABLE_PLACEHOLDERS
from ...services.gemini.knowledge_base import KNOWLEDGE_BASE_DIR
from ...services.documents.resume_word import ensure_resume_template
from ...paths import default_resume_template

class GmailConnectWorker(QThread):
    finished_with_result = Signal(bool, str)

    def run(self):
        try:
            from ...services.gmail.client import GmailClient
            GmailClient.connect()
        except Exception as exc:
            self.finished_with_result.emit(False, str(exc))
        else:
            self.finished_with_result.emit(True, "Google account authorization completed.")

class SettingsDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent); self.setWindowTitle("Settings"); self.resize(620,500); layout=QVBoxLayout(self); self.tabs=QTabWidget(); layout.addWidget(self.tabs)
        settings = read_settings()
        general=QWidget(); general_layout=QVBoxLayout(general)
        general_layout.addWidget(QLabel("Gemini keys are stored in the operating system credential store."))
        self.keys=QTableWidget(0,2); self.keys.setHorizontalHeaderLabels(["Saved API keys", "Use for requests"]); self.keys.setSelectionBehavior(QTableWidget.SelectRows); self.keys.setEditTriggers(QTableWidget.NoEditTriggers); general_layout.addWidget(self.keys)
        self.keys.itemChanged.connect(self.on_key_enabled_changed)
        row=QHBoxLayout(); self.new_key=QLineEdit(); self.new_key.setPlaceholderText("Paste Gemini API key"); self.new_key.setEchoMode(QLineEdit.Password); add=QPushButton("Add key"); remove=QPushButton("Remove selected"); row.addWidget(self.new_key); row.addWidget(add); row.addWidget(remove); general_layout.addLayout(row)
        form=QFormLayout()
        self.model=QComboBox()
        self.model.setEditable(True)
        self.model.addItems(["gemini-3.8-flash", "gemini-3.5-flash-lite"])
        self.model.setCurrentText(settings.get("gemini_model", "gemini-3.8-flash"))
        self.model.setToolTip("Choose a model or type another supported Gemini model ID.")
        form.addRow("Gemini model",self.model)
        self.attempts = QSpinBox()
        self.attempts.setRange(1, 10)
        self.attempts.setValue(validated_settings(settings)["gemini_attempts_per_key"])
        self.attempts.setToolTip("Number of times each enabled API key can be tried for one generation.")
        form.addRow("Attempts per key", self.attempts)
        general_layout.addLayout(form); self.tabs.addTab(general,"Gemini")
        prompts = QWidget()
        prompt_layout = QVBoxLayout(prompts)
        prompt_layout.addWidget(QLabel("Prompt variables: " + AVAILABLE_PLACEHOLDERS))
        prompt_layout.addWidget(QLabel("Generation prompt"))
        self.generation_prompt = QPlainTextEdit(settings.get("generation_prompt", GENERATION_PROMPT))
        prompt_layout.addWidget(self.generation_prompt)
        prompt_layout.addWidget(QLabel("Regeneration prompt"))
        self.regeneration_prompt = QPlainTextEdit(settings.get("regeneration_prompt", REGENERATION_PROMPT))
        prompt_layout.addWidget(self.regeneration_prompt)
        self.tabs.addTab(prompts, "Prompts")
        gmail_page = QWidget()
        gmail_layout = QVBoxLayout(gmail_page)
        gmail_layout.addWidget(QLabel("Connect the app to Gmail using an OAuth Desktop client created in Google Cloud."))
        self.gmail_client_file = QLineEdit(settings.get("gmail_oauth_client_file", ""))
        gmail_row = QHBoxLayout()
        oauth_label = QLabel("OAuth JSON")
        oauth_info = QToolButton()
        oauth_info.setText("ⓘ")
        oauth_info.setToolTip(
            "How to get this file:\n"
            "1. Open Google Cloud Console and select or create a project.\n"
            "2. Enable the Gmail API for that project.\n"
            "3. Configure the OAuth consent screen and add your Google account as a test user if the app is in testing.\n"
            "4. Open APIs & Services > Credentials > Create Credentials > OAuth client ID.\n"
            "5. Choose Desktop app, create it, then download the JSON file.\n"
            "6. Choose that downloaded JSON here and click Connect Google account."
        )
        gmail_row.addWidget(oauth_label)
        gmail_row.addWidget(oauth_info)
        gmail_row.addWidget(self.gmail_client_file)
        gmail_browse = QPushButton("Choose OAuth JSON…")
        gmail_row.addWidget(gmail_browse)
        gmail_layout.addLayout(gmail_row)
        token_path = Path.home() / ".resume-mate" / "gmail_token.json"
        self.gmail_status = QLabel("Connected" if token_path.exists() else "Not connected")
        gmail_layout.addWidget(self.gmail_status)
        gmail_actions = QHBoxLayout()
        self.connect_gmail_button = QPushButton("Connect Google account")
        self.disconnect_gmail_button = QPushButton("Disconnect")
        self.disconnect_gmail_button.setEnabled(token_path.exists())
        gmail_actions.addWidget(self.connect_gmail_button)
        gmail_actions.addWidget(self.disconnect_gmail_button)
        gmail_layout.addLayout(gmail_actions)
        gmail_layout.addStretch()
        self.tabs.addTab(gmail_page, "Gmail")
        gmail_browse.clicked.connect(self.choose_gmail_client_file)
        self.connect_gmail_button.clicked.connect(self.connect_gmail)
        self.disconnect_gmail_button.clicked.connect(self.disconnect_gmail)
        self.build_knowledge_base_tab()
        config_ui=QWidget(); config_layout=QVBoxLayout(config_ui)
        resume_group=QWidget(); resume_form=QFormLayout(resume_group)
        self.resume_name=QLineEdit(settings.get("resume_name", "Saqib Ali Shah"))
        resume_form.addRow("Name", self.resume_name)
        self.contact_number=QLineEdit(settings.get("contact_number", ""))
        self.resume_email=QLineEdit(settings.get("resume_email", ""))
        self.portfolio_link=QLineEdit(settings.get("portfolio_link", ""))
        self.github_link=QLineEdit(settings.get("github_link", ""))
        self.linkedin_link=QLineEdit(settings.get("linkedin_link", ""))
        resume_form.addRow("Contact number", self.contact_number)
        resume_form.addRow("Email", self.resume_email)
        resume_form.addRow("Portfolio link", self.portfolio_link)
        resume_form.addRow("GitHub link", self.github_link)
        resume_form.addRow("LinkedIn link", self.linkedin_link)
        config_layout.addWidget(QLabel("Resume config")); config_layout.addWidget(resume_group)
        self.paragraph_indent = QDoubleSpinBox(); self.paragraph_indent.setRange(0, 2); self.paragraph_indent.setSingleStep(0.05); self.paragraph_indent.setSuffix(" in")
        self.paragraph_indent.setValue(float(settings.get("resume_paragraph_indent", 0.25)))
        self.bullet_indent = QDoubleSpinBox(); self.bullet_indent.setRange(0, 2); self.bullet_indent.setSingleStep(0.05); self.bullet_indent.setSuffix(" in")
        saved_bullet_indent = float(settings.get("resume_bullet_indent", 0.25))
        if settings.get("resume_bullet_indent_mode") != "additional":
            saved_bullet_indent = max(0, saved_bullet_indent - self.paragraph_indent.value())
        self.bullet_indent.setValue(saved_bullet_indent)
        self.bullet_hanging_indent = QDoubleSpinBox(); self.bullet_hanging_indent.setRange(0, 1); self.bullet_hanging_indent.setSingleStep(0.05); self.bullet_hanging_indent.setSuffix(" in")
        self.bullet_hanging_indent.setValue(float(settings.get("resume_bullet_hanging_indent", 0.1)))
        self.indent_summary = QCheckBox("Apply paragraph indentation to Summary")
        self.indent_summary.setChecked(bool(settings.get("resume_indent_summary", False)))
        indent_group = QWidget(); indent_form = QFormLayout(indent_group)
        indent_form.addRow("Paragraph indentation", self.paragraph_indent)
        indent_form.addRow("Additional bullet indentation", self.bullet_indent)
        indent_form.addRow("Bullet marker to text gap", self.bullet_hanging_indent)
        indent_form.addRow(self.indent_summary)
        config_layout.addWidget(QLabel("Indentation")); config_layout.addWidget(indent_group)
        resume_styles = settings.get("resume_styles", {})
        self.resume_style_controls = {}
        style_box = QWidget(); style_layout = QGridLayout(style_box)
        style_layout.setColumnMinimumWidth(0, 20)
        style_layout.addWidget(QLabel("Field"), 0, 1)
        style_layout.addWidget(QLabel("Bold"), 0, 2)
        style_layout.addWidget(QLabel("Italic"), 0, 3)
        style_layout.addWidget(QLabel("Underline"), 0, 4)
        style_layout.addWidget(QLabel("Font size"), 0, 5)
        style_layout.addWidget(QLabel("Line height"), 0, 6)
        style_layout.addWidget(QLabel("Space before (pt)"), 0, 7)
        style_layout.addWidget(QLabel("Space after (pt)"), 0, 8)
        style_fields = [
            ("Contact", "contact_number", "Contact number"), ("Contact", "contact_email", "Email"),
            ("Contact", "contact_portfolio", "Portfolio link"), ("Contact", "contact_github", "GitHub link"),
            ("Contact", "contact_linkedin", "LinkedIn link"),
            ("Education", "education_institute", "Institute"), ("Education", "education_date", "Date"),
            ("Education", "education_degree", "Degree"), ("Education", "education_location", "Location"),
            ("Experience", "experience_role", "Role"), ("Experience", "experience_date", "Date"),
            ("Experience", "experience_company", "Company"), ("Experience", "experience_location", "Location"),
            ("Projects", "project_name", "Project name"), ("Projects", "project_tech_stack", "Tech stack"),
            ("Certifications", "certification_name", "Certification name"), ("Certifications", "certification_provider", "Provider"),
            ("Technical skills", "skill_category", "Category"), ("Technical skills", "skill_items", "Items"),
        ]
        style_defaults = {
            "contact_email": {"underline": True}, "contact_portfolio": {"underline": True},
            "contact_github": {"underline": True}, "contact_linkedin": {"underline": True},
            "education_institute": {"bold": True}, "education_date": {"bold": True},
            "experience_role": {"bold": True}, "experience_date": {"bold": True},
            "project_name": {"bold": True},
            "certification_name": {"bold": True},
            "skill_category": {"bold": True},
        }
        row_index = 1
        current_group = None
        for group, key, label in style_fields:
            if group != current_group:
                subsection_label = QLabel(group)
                subsection_font = subsection_label.font(); subsection_font.setBold(True); subsection_label.setFont(subsection_font)
                style_layout.addWidget(subsection_label, row_index, 0)
                row_index += 1
                current_group = group
            bold = QCheckBox(); italic = QCheckBox(); underline = QCheckBox(); size = QComboBox(); line_height = QComboBox()
            space_before = QComboBox(); space_after = QComboBox()
            size.addItems(["8", "9", "10", "11", "12", "13", "14", "16", "18", "20", "24", "28", "32"])
            line_height.addItems(["0.8", "0.9", "1.0", "1.15", "1.25", "1.5", "1.75", "2.0"])
            spacing_values = ["0", "2", "4", "6", "8", "10", "12", "16", "20", "24"]
            space_before.addItems(spacing_values); space_after.addItems(spacing_values)
            field_style = {**style_defaults.get(key, {}), **resume_styles.get(key, {})}
            bold.setChecked(bool(field_style.get("bold", False)))
            italic.setChecked(bool(field_style.get("italic", False)))
            underline.setChecked(bool(field_style.get("underline", False)))
            size.setCurrentText(str(field_style.get("size", 12)))
            line_height.setCurrentText(str(field_style.get("line_height", 1.0)))
            space_before.setCurrentText(str(field_style.get("space_before", 0)))
            space_after.setCurrentText(str(field_style.get("space_after", 0)))
            style_layout.addWidget(QLabel(label), row_index, 1)
            style_layout.addWidget(bold, row_index, 2)
            style_layout.addWidget(italic, row_index, 3)
            style_layout.addWidget(underline, row_index, 4)
            style_layout.addWidget(size, row_index, 5)
            style_layout.addWidget(line_height, row_index, 6)
            style_layout.addWidget(space_before, row_index, 7)
            style_layout.addWidget(space_after, row_index, 8)
            self.resume_style_controls[key] = (bold, italic, underline, size, line_height, space_before, space_after)
            row_index += 1
        config_layout.addWidget(QLabel("Resume field styling")); config_layout.addWidget(style_box)
        ui_group=QWidget(); ui_form=QFormLayout(ui_group)
        self.theme=QComboBox(); self.theme.addItems(["System","Light","Dark"]); self.theme.setCurrentText(settings.get("theme","System"))
        ui_form.addRow("App theme", self.theme)
        config_layout.addWidget(QLabel("UI")); config_layout.addWidget(ui_group); config_layout.addStretch()
        config_scroll = QScrollArea(); config_scroll.setWidgetResizable(True); config_scroll.setWidget(config_ui)
        self.tabs.addTab(config_scroll, "Config/UI")
        self.theme.currentTextChanged.connect(self.update_config_tab_icon)
        locations=QWidget(); location_form=QFormLayout(locations)
        self.db_path=QLineEdit(settings.get("database_path",str(database_path())))
        self.output_path=QLineEdit(settings.get("output_directory",str(output_directory())))
        self.settings_path=QLineEdit(str(current_settings_path()))
        self.settings_path.setReadOnly(True)
        self.template_path=QLineEdit(settings.get("resume_template") or str(default_resume_template()))
        dbrow=QHBoxLayout();dbrow.addWidget(self.db_path);dbbrowse=QPushButton("Browse…");dbrow.addWidget(dbbrowse)
        outrow=QHBoxLayout();outrow.addWidget(self.output_path);outbrowse=QPushButton("Browse…");outrow.addWidget(outbrowse)
        settingsrow=QHBoxLayout();settingsrow.addWidget(self.settings_path);settingsbrowse=QPushButton("Browse…");settingsrow.addWidget(settingsbrowse)
        templaterow=QHBoxLayout()
        templaterow.addWidget(self.template_path)
        templatebrowse=QPushButton("Browse…")
        download_template=QPushButton()
        download_template.setIcon(QIcon(str(Path(__file__).resolve().parents[3] / "assets" / "download.svg")))
        download_template.setIconSize(QSize(18, 18))
        download_template.setToolTip("Download a copy of the resume template")
        templaterow.addWidget(templatebrowse)
        templaterow.addWidget(download_template)
        location_form.addRow("SQLite database file",dbrow)
        location_form.addRow("Generated files folder",outrow)
        location_form.addRow("Settings JSON file",settingsrow)
        location_form.addRow("Resume Word template",templaterow)
        self.tabs.addTab(locations,"Storage")
        assets = Path(__file__).resolve().parents[3] / "assets"
        tab_icons = {
            "Gemini": "ai.svg",
            "Prompts": "prompts.svg",
            "Gmail": "gmail.svg",
            "Knowledge Base": "knowledge_base.svg",
            "Storage": "archive.svg",
            "Config/UI": f"config-{self._config_icon_variant(settings.get('theme', 'System'))}.svg",
        }
        for index in range(self.tabs.count()):
            title = self.tabs.tabText(index)
            icon_file = tab_icons.get(title)
            if icon_file:
                self.tabs.setTabIcon(index, QIcon(str(assets / icon_file)))
        dbbrowse.clicked.connect(lambda:self.browse_file(self.db_path))
        outbrowse.clicked.connect(lambda:self.browse_folder(self.output_path))
        settingsbrowse.clicked.connect(self.browse_settings_path)
        templatebrowse.clicked.connect(lambda:self.browse_file(self.template_path,"Word template (*.docx)"))
        download_template.clicked.connect(self.download_template_copy)
        buttons=QDialogButtonBox(QDialogButtonBox.Save)
        buttons.accepted.connect(self.save)
        layout.addWidget(buttons)
        add.clicked.connect(self.add_key); remove.clicked.connect(self.remove_key); self.reload()
        self.reload_knowledge_files()
    def build_knowledge_base_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel(f"Fact files used by Gemini: {KNOWLEDGE_BASE_DIR}"))
        self.knowledge_files = QTableWidget(0, 2)
        self.knowledge_files.setHorizontalHeaderLabels(["Markdown file", "Size"])
        self.knowledge_files.setSelectionBehavior(QTableWidget.SelectRows)
        self.knowledge_files.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.knowledge_files)
        self.knowledge_preview = QPlainTextEdit()
        self.knowledge_preview.setReadOnly(True)
        self.knowledge_preview.setPlaceholderText("Select a file to preview it.")
        layout.addWidget(self.knowledge_preview)
        buttons = QHBoxLayout()
        upload = QPushButton("Upload Markdown")
        upload.setIcon(QIcon(str(Path(__file__).resolve().parents[3] / "assets" / "upload.svg")))
        upload.setIconSize(QSize(18, 18))
        delete = QPushButton("Delete selected")
        buttons.addWidget(upload)
        buttons.addWidget(delete)
        layout.addLayout(buttons)
        self.tabs.addTab(page, "Knowledge Base")
        upload.clicked.connect(self.upload_knowledge_files)
        delete.clicked.connect(self.delete_knowledge_file)
        self.knowledge_files.itemSelectionChanged.connect(self.preview_knowledge_file)

    @staticmethod
    def _config_icon_variant(theme):
        if theme in ("Light", "Dark"):
            return theme.lower()
        app = QApplication.instance()
        hints = app.styleHints() if app else None
        scheme = hints.colorScheme() if hints and hasattr(hints, "colorScheme") else Qt.ColorScheme.Unknown
        return "dark" if scheme == Qt.ColorScheme.Dark else "light"

    def update_config_tab_icon(self, theme):
        assets = Path(__file__).resolve().parents[3] / "assets"
        icon_path = assets / f"config-{self._config_icon_variant(theme)}.svg"
        for index in range(self.tabs.count()):
            if self.tabs.tabText(index) == "Config/UI":
                self.tabs.setTabIcon(index, QIcon(str(icon_path)))
                return

    def reload_knowledge_files(self):
        KNOWLEDGE_BASE_DIR.mkdir(parents=True, exist_ok=True)
        files = sorted(KNOWLEDGE_BASE_DIR.glob("*.md"))
        self.knowledge_files.setRowCount(len(files))
        for row, path in enumerate(files):
            self.knowledge_files.setItem(row, 0, QTableWidgetItem(path.name))
            self.knowledge_files.setItem(row, 1, QTableWidgetItem(f"{path.stat().st_size:,} bytes"))
        self.knowledge_files.resizeColumnsToContents()
        if not files:
            self.knowledge_preview.clear()

    def selected_knowledge_file(self):
        row = self.knowledge_files.currentRow()
        if row < 0 or self.knowledge_files.item(row, 0) is None:
            return None
        return KNOWLEDGE_BASE_DIR / self.knowledge_files.item(row, 0).text()

    def preview_knowledge_file(self):
        path = self.selected_knowledge_file()
        if path and path.is_file():
            self.knowledge_preview.setPlainText(path.read_text(encoding="utf-8"))

    def upload_knowledge_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Upload candidate fact files", "", "Markdown files (*.md)"
        )
        if not paths:
            return
        KNOWLEDGE_BASE_DIR.mkdir(parents=True, exist_ok=True)
        for source in paths:
            source_path = Path(source)
            destination = KNOWLEDGE_BASE_DIR / source_path.name
            if destination.exists():
                answer = QMessageBox.question(
                    self, "Replace file?", f"{source_path.name} already exists. Replace it?"
                )
                if answer != QMessageBox.Yes:
                    continue
            try:
                destination.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                QMessageBox.warning(self, "Upload failed", f"Could not upload {source_path.name}:\n{exc}")
        self.reload_knowledge_files()

    def delete_knowledge_file(self):
        path = self.selected_knowledge_file()
        if not path:
            return
        answer = QMessageBox.question(
            self, "Delete fact file?", f"Permanently delete {path.name} from the knowledge base?"
        )
        if answer != QMessageBox.Yes:
            return
        try:
            path.unlink()
        except OSError as exc:
            QMessageBox.warning(self, "Delete failed", str(exc))
            return
        self.reload_knowledge_files()

    def reload(self):
        try:keys=KeyStore.list_saved_keys()
        except Exception as exc:QMessageBox.warning(self,"Keychain",str(exc));keys=[]
        disabled = set(read_settings().get("disabled_gemini_key_labels", []))
        self.keys.blockSignals(True)
        self.keys.setRowCount(len(keys))
        for row,(label,_) in enumerate(keys):
            label_item = QTableWidgetItem(label)
            label_item.setFlags(label_item.flags() & ~Qt.ItemIsEditable)
            enabled_item = QTableWidgetItem()
            enabled_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            enabled_item.setCheckState(Qt.Unchecked if label in disabled else Qt.Checked)
            self.keys.setItem(row,0,label_item)
            self.keys.setItem(row,1,enabled_item)
        self.keys.blockSignals(False)
        self.keys.resizeColumnsToContents()
    def on_key_enabled_changed(self, item):
        if item.column() != 1:
            return
        label_item = self.keys.item(item.row(), 0)
        if label_item is None:
            return
        KeyStore.set_enabled(label_item.text(), item.checkState() == Qt.Checked)
    def add_key(self):
        value=self.new_key.text().strip()
        if not value:QMessageBox.information(self,"Gemini key","Paste a key first.");return
        try:KeyStore.add(value)
        except Exception as exc:QMessageBox.critical(self,"Could not save key",str(exc));return
        self.new_key.clear();self.reload()
    def remove_key(self):
        row=self.keys.currentRow()
        if row<0:return
        label=self.keys.item(row,0).text()
        if QMessageBox.question(self,"Remove key",f"Remove {label}?")==QMessageBox.Yes:KeyStore.remove(label);self.reload()
    def save(self, *, reload_selected=False):
        window = self.parent()
        while window and not hasattr(window, "apply_theme"):
            window = window.parent()
        selected_path = Path(self.settings_path.text().strip()).expanduser().resolve()
        previous_path = current_settings_path().resolve()
        switching = selected_path != previous_path
        # A running worker may still hold a session for the current database.
        workers = list(getattr(window, "workers", []))
        workers += [getattr(window, "email_worker", None), getattr(self, "gmail_worker", None)]
        if any(worker is not None and worker.isRunning() for worker in workers):
            self.settings_path.setText(str(previous_path))
            QMessageBox.warning(self, "Work in progress", "Wait for the current operation to finish before saving settings.")
            return
        if (switching or reload_selected) and selected_path.exists():
            try:
                load_settings_file(selected_path)
                activate_settings_file(selected_path)
                from ... import database
                database.reconfigure_database()
                database.initialize_database()
            except Exception as exc:
                activate_settings_file(previous_path)
                self.settings_path.setText(str(previous_path))
                from ... import database
                database.reconfigure_database()
                QMessageBox.critical(self, "Could not load settings", str(exc))
                return
            if window:
                window.apply_theme(validated_settings().get("theme", "System"))
                window.refresh()
                if hasattr(window, "reload_settings_page"):
                    window.reload_settings_page()
            self.accept()
            return
        settings=read_settings()
        previous_output_directory = Path(settings.get("output_directory", str(output_directory()))).expanduser()
        settings["gemini_model"]=self.model.currentText().strip() or "gemini-3.8-flash"
        settings["gemini_attempts_per_key"] = self.attempts.value()
        settings["theme"]=self.theme.currentText()
        settings["database_path"]=self.db_path.text().strip()
        settings["output_directory"]=self.output_path.text().strip()
        settings["resume_name"]=self.resume_name.text().strip() or "Saqib Ali Shah"
        settings["contact_number"] = self.contact_number.text().strip()
        settings["resume_email"] = self.resume_email.text().strip()
        settings["portfolio_link"] = self.portfolio_link.text().strip()
        settings["github_link"] = self.github_link.text().strip()
        settings["linkedin_link"] = self.linkedin_link.text().strip()
        settings["resume_styles"] = {
            key: {"bold": bold.isChecked(), "italic": italic.isChecked(), "underline": underline.isChecked(), "size": int(size.currentText()), "line_height": float(line_height.currentText()), "space_before": int(space_before.currentText()), "space_after": int(space_after.currentText())}
            for key, (bold, italic, underline, size, line_height, space_before, space_after) in self.resume_style_controls.items()
        }
        settings["resume_paragraph_indent"] = self.paragraph_indent.value()
        settings["resume_bullet_indent"] = self.bullet_indent.value()
        settings["resume_bullet_indent_mode"] = "additional"
        settings["resume_bullet_hanging_indent"] = self.bullet_hanging_indent.value()
        settings["resume_indent_summary"] = self.indent_summary.isChecked()
        settings["resume_template"]=self.template_path.text().strip()
        settings["gmail_oauth_client_file"] = self.gmail_client_file.text().strip()
        settings["generation_prompt"] = self.generation_prompt.toPlainText()
        settings["regeneration_prompt"] = self.regeneration_prompt.toPlainText()
        settings = validated_settings(settings)
        if not settings.get("database_path", "").strip() or not settings.get("output_directory", "").strip():
            QMessageBox.warning(self, "Invalid settings", "Choose both a database file path and a generated files folder.")
            return
        if not self.settings_path.text().strip():
            QMessageBox.warning(self, "Settings path required", "Choose a path for the settings JSON file.")
            return
        next_output_directory = Path(settings["output_directory"]).expanduser()
        if not switching and previous_output_directory != next_output_directory:
            self._relocate_saved_document_paths(previous_output_directory, next_output_directory)
        write_settings(settings, selected_path)
        from ... import database
        try:
            database.reconfigure_database()
            database.initialize_database()
        except Exception as exc:
            QMessageBox.critical(self, "Database unavailable", f"Could not open the configured database:\n{exc}")
            return
        if window:
            window.apply_theme(settings["theme"])
            window.refresh()
            window.email_page.refresh()
            if switching and hasattr(window, "reload_settings_page"):
                window.reload_settings_page()
        assets = Path(__file__).resolve().parents[3] / "assets"
        self.update_config_tab_icon(settings["theme"])
        self.accept()

    @staticmethod
    def _relocate_saved_document_paths(previous_root, next_root):
        """Convert paths in saved drafts when generated files moved with storage."""
        from ...database import Draft, EmailDraft, Session
        from ...settings import resolve_generated_path
        previous_root = previous_root.resolve()
        next_root = next_root.resolve()

        def relocated(value):
            if not value:
                return value
            path = Path(value).expanduser()
            if not path.is_absolute():
                return value
            try:
                relative = path.relative_to(previous_root)
            except ValueError:
                return value
            candidate = next_root / relative
            if candidate.is_file():
                return relative.as_posix()
            # Older settings may already point at the moved folder while draft
            # paths still refer to the previous location.
            resolved = resolve_generated_path(value)
            return resolved.relative_to(next_root).as_posix() if resolved and resolved.is_file() and resolved.is_relative_to(next_root) else value

        with Session.begin() as session:
            for draft in session.query(Draft).all():
                try:
                    package = json.loads(draft.content)
                except (ValueError, TypeError):
                    continue
                files = package.get("files", {})
                changed = False
                for key, value in list(files.items()):
                    replacement = relocated(value)
                    if replacement != value:
                        files[key] = replacement
                        changed = True
                if changed:
                    draft.content = json.dumps(package, ensure_ascii=False)
            for email_draft in session.query(EmailDraft).all():
                email_draft.resume_path = relocated(email_draft.resume_path)
    def browse_file(self,field,file_filter="SQLite database (*.sqlite3 *.db)"):
        path,_=QFileDialog.getOpenFileName(self,"Choose file",field.text(),file_filter)
        if path:field.setText(path)
    def browse_folder(self,field):
        path=QFileDialog.getExistingDirectory(self,"Choose generated files folder",field.text())
        if path:field.setText(path)
    def browse_settings_path(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Choose settings JSON location",
            self.settings_path.text(),
            "JSON files (*.json)",
            options=QFileDialog.DontConfirmOverwrite,
        )
        if path:
            if not path.lower().endswith(".json"):
                path += ".json"
            self.settings_path.setText(path)
            self.save(reload_selected=True)
    def choose_gmail_client_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose Google OAuth client JSON", "", "JSON files (*.json)")
        if path:
            self.gmail_client_file.setText(path)
    def connect_gmail(self):
        settings = read_settings()
        settings["gmail_oauth_client_file"] = self.gmail_client_file.text().strip()
        write_settings(settings)
        self.connect_gmail_button.setEnabled(False)
        self.gmail_status.setText("Waiting for Google sign-in in your browser…")
        self.gmail_worker = GmailConnectWorker(self)
        self.gmail_worker.finished_with_result.connect(self.gmail_connection_finished)
        self.gmail_worker.start()
    def gmail_connection_finished(self, success, message):
        self.connect_gmail_button.setEnabled(True)
        self.disconnect_gmail_button.setEnabled(success)
        self.gmail_status.setText("Connected to Google account" if success else "Connection failed")
        if success:
            QMessageBox.information(self, "Gmail connected", message)
        else:
            QMessageBox.critical(self, "Google connection failed", message)
    def disconnect_gmail(self):
        answer = QMessageBox.question(
            self, "Disconnect Gmail", "Remove this app's saved Google authorization from this computer?"
        )
        if answer != QMessageBox.Yes:
            return
        self.disconnect_gmail_button.setEnabled(False)
        self.gmail_status.setText("Disconnecting…")
        from ...services.gmail.worker import GmailActionWorker
        self.gmail_worker = GmailActionWorker("disconnect")
        self.gmail_worker.completed.connect(self.gmail_disconnect_finished)
        self.gmail_worker.start()

    def gmail_disconnect_finished(self, _action, success, message):
        self.gmail_status.setText("Not connected" if success else "Disconnect failed")
        self.disconnect_gmail_button.setEnabled(not success)
        if not success:
            QMessageBox.warning(self, "Disconnect failed", message)
    def download_template_copy(self):
        source = ensure_resume_template(self.template_path.text().strip())
        destination, _ = QFileDialog.getSaveFileName(
            self,
            "Download resume template",
            "Resume Mate Template.docx",
            "Word document (*.docx)",
        )
        if not destination:
            return
        if not destination.lower().endswith(".docx"):
            destination += ".docx"
        try:
            Path(destination).write_bytes(source.read_bytes())
        except OSError as exc:
            QMessageBox.warning(self, "Template export failed", str(exc))
            return
        QMessageBox.information(self, "Template downloaded", f"Template saved to:\n{destination}")
