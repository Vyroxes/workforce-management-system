from pathlib import Path
import logging
import sys
import argparse

from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from app.database.database import configure_database, default_database_path
from app.database.seed import seed_admin
from app.ui.login_window import LoginWindow
from app.utils.logging_config import configure_logging
from app.ui.theme import ThemeManager


def main(demo=False, reset_demo=False):
    app = QApplication(sys.argv)
    app.setApplicationName("Workforce Management System")
    app.setOrganizationName("WorkforceManagement")
    resources = Path(__file__).resolve().parent / "app" / "resources"
    app.setWindowIcon(QIcon(str(resources / "icons" / "icon.ico")))
    app.theme_manager = ThemeManager(app)
    try:
        database_path = default_database_path()
        if demo:
            database_path = database_path.parent / 'demo' / 'workforce.db'
        configure_logging(database_path.parent / 'logs')
        logging.getLogger("wms").info("Application started")
        configure_database(database_path)
        if demo:
            from app.database.demo import seed_demo
            seed_demo(reset=reset_demo)
        else:
            seed_admin()
    except Exception:
        logging.getLogger("wms").exception("Application initialization failed")
        QMessageBox.critical(None, "Błąd uruchomienia", "Nie można otworzyć bazy lub pliku logów. Sprawdź dostęp do katalogu danych.")
        return 1
    def log_unhandled(exc_type, exc_value, exc_traceback):
        logging.getLogger("wms").error("Unhandled error", exc_info=(exc_type, exc_value, exc_traceback))
        QMessageBox.critical(None, "Błąd aplikacji", "Wystąpił nieoczekiwany błąd. Szczegóły techniczne zapisano w logu.")

    sys.excepthook = log_unhandled
    app.aboutToQuit.connect(lambda: logging.getLogger("wms").info("Application stopped"))
    window = LoginWindow()
    if demo:
        window.setWindowTitle('Logowanie - DEMO')
    window.show()
    QTimer.singleShot(0, window.auto_login)
    return app.exec()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Workforce Management System')
    parser.add_argument('--demo', action='store_true', help='Osobna baza z danymi demonstracyjnymi')
    parser.add_argument('--reset-demo', action='store_true', help='Odtwórz dane demonstracyjne (wymaga --demo)')
    args = parser.parse_args()
    if args.reset_demo and not args.demo:
        parser.error('--reset-demo wymaga --demo')
    sys.exit(main(args.demo, args.reset_demo))
