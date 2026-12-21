from PySide6.QtCore import Qt
from .dialog import SettingsDialog

class SettingsPage(SettingsDialog):
    """The settings editor embedded as a normal page in the main window."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Widget)
        self.setWindowTitle("")

    def accept(self):
        # Embedded page stays visible after saving preferences.
        pass
