from pathlib import Path
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QFormLayout, QTabWidget, QWidget, QFileDialog, QPlainTextEdit
from ...services.credentials import KeyStore
from ...settings import database_path, output_directory, read_settings, write_settings
from ...services.generation.prompt_templates import GENERATION_PROMPT, REGENERATION_PROMPT, AVAILABLE_PLACEHOLDERS

class SettingsDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent); self.setWindowTitle("Settings"); self.resize(620,500); layout=QVBoxLayout(self); self.tabs=QTabWidget(); layout.addWidget(self.tabs)
        settings = read_settings()
        general=QWidget(); general_layout=QVBoxLayout(general)
        general_layout.addWidget(QLabel("Gemini keys are stored in the operating system credential store."))
        self.keys=QTableWidget(0,1); self.keys.setHorizontalHeaderLabels(["Saved API keys"]); self.keys.setSelectionBehavior(QTableWidget.SelectRows); self.keys.setEditTriggers(QTableWidget.NoEditTriggers); general_layout.addWidget(self.keys)
        row=QHBoxLayout(); self.new_key=QLineEdit(); self.new_key.setPlaceholderText("Paste Gemini API key"); self.new_key.setEchoMode(QLineEdit.Password); add=QPushButton("Add key"); remove=QPushButton("Remove selected"); row.addWidget(self.new_key); row.addWidget(add); row.addWidget(remove); general_layout.addLayout(row)
        form=QFormLayout(); self.model=QLineEdit(read_settings().get("gemini_model","gemini-2.5-flash")); form.addRow("Gemini model",self.model)
        from PySide6.QtWidgets import QComboBox
        self.theme=QComboBox();self.theme.addItems(["System","Light","Dark"]);self.theme.setCurrentText(read_settings().get("theme","System"));form.addRow("App theme",self.theme)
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
        locations=QWidget(); location_form=QFormLayout(locations)
        self.db_path=QLineEdit(settings.get("database_path",str(database_path())))
        self.output_path=QLineEdit(settings.get("output_directory",str(output_directory())))
        self.template_path=QLineEdit(settings.get("resume_template",str(Path(__file__).resolve().parents[3]/"templates"/"resume_template.docx")))
        dbrow=QHBoxLayout();dbrow.addWidget(self.db_path);dbbrowse=QPushButton("Browse…");dbrow.addWidget(dbbrowse)
        outrow=QHBoxLayout();outrow.addWidget(self.output_path);outbrowse=QPushButton("Browse…");outrow.addWidget(outbrowse)
        templaterow=QHBoxLayout();templaterow.addWidget(self.template_path);templatebrowse=QPushButton("Browse…");templaterow.addWidget(templatebrowse)
        location_form.addRow("SQLite database file",dbrow)
        location_form.addRow("Generated files folder",outrow)
        location_form.addRow("Resume Word template",templaterow)
        self.tabs.addTab(locations,"Storage")
        dbbrowse.clicked.connect(lambda:self.browse_file(self.db_path))
        outbrowse.clicked.connect(lambda:self.browse_folder(self.output_path))
        templatebrowse.clicked.connect(lambda:self.browse_file(self.template_path,"Word template (*.docx)"))
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Close); buttons.accepted.connect(self.save); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
        add.clicked.connect(self.add_key); remove.clicked.connect(self.remove_key); self.reload()
    def reload(self):
        try:keys=KeyStore.list_keys()
        except Exception as exc:QMessageBox.warning(self,"Keychain",str(exc));keys=[]
        self.keys.setRowCount(len(keys))
        for row,(label,_) in enumerate(keys):self.keys.setItem(row,0,QTableWidgetItem(label))
        self.keys.resizeColumnsToContents()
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
    def save(self):
        settings=read_settings()
        settings["gemini_model"]=self.model.text().strip() or "gemini-2.5-flash"
        settings["theme"]=self.theme.currentText()
        settings["database_path"]=self.db_path.text().strip()
        settings["output_directory"]=self.output_path.text().strip()
        settings["resume_template"]=self.template_path.text().strip()
        settings["generation_prompt"] = self.generation_prompt.toPlainText()
        settings["regeneration_prompt"] = self.regeneration_prompt.toPlainText()
        write_settings(settings)
        window=self.parent()
        while window and not hasattr(window,"apply_theme"):window=window.parent()
        if window:window.apply_theme(settings["theme"])
        self.accept()
    def browse_file(self,field,file_filter="SQLite database (*.sqlite3 *.db)"):
        path,_=QFileDialog.getOpenFileName(self,"Choose file",field.text(),file_filter)
        if path:field.setText(path)
    def browse_folder(self,field):
        path=QFileDialog.getExistingDirectory(self,"Choose generated files folder",field.text())
        if path:field.setText(path)
