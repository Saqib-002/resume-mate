import sys
from PySide6.QtWidgets import QApplication
from .database import initialize_database
from .ui import MainWindow

def main():
    initialize_database()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__": main()
