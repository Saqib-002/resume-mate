import sys
from .diagnostics import configure_diagnostics
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from .database import initialize_database
from .paths import resource_root
from .ui import MainWindow

def main():
    configure_diagnostics()
    initialize_database()
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(resource_root() / "assets" / "resume-mate-transparent.ico")))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__": main()
