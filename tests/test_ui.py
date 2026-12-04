import os
import sys
from datetime import date, time, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QInputDialog, QMessageBox, QPushButton, QWidget

from app.logic.auth import authenticate_user
from app.logic.employees import delete_catalog, list_catalog, list_employees, save_catalog
from app.logic.schedules import create_month_schedule
from app.logic.tasks import save_task, start_task
from app.logic.work_time import start_work
from app.logic.work_time import get_active_work
from app.ui.dialogs.absence_dialog import AbsenceDialog
from app.ui.dialogs.employee_dialog import EmployeeDialog
from app.ui.dialogs.schedule_dialog import ScheduleDialog
from app.ui.dialogs.task_dialog import TaskDialog
from app.ui.login_window import LoginWindow
from app.ui.main_window import MainWindow
from app.utils.datetime_utils import utcnow


def test_all_pages_charts_and_dialogs_with_real_data(system, monkeypatch):
    app = QApplication.instance() or QApplication([])
    if not QFontDatabase.families() and Path("C:/Windows/Fonts/segoeui.ttf").exists():
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
    app.setStyleSheet(Path("app/resources/styles/main.qss").read_text(encoding="utf-8"))

    def unexpected_message(*args):
        raise AssertionError(f"Unexpected dialog: {args[1:]}")

    monkeypatch.setattr(QMessageBox, "warning", unexpected_message)
    monkeypatch.setattr(QMessageBox, "critical", unexpected_message)
    signal_errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *error: signal_errors.append(error))
    today = date.today()
    for kind in ("positions", "departments"):
        save_catalog(system["admin"], kind, "Archiwalne")
        archived = next(item for item in list_catalog(system["admin"], kind) if item.name == "Archiwalne")
        delete_catalog(system["admin"], kind, archived.id)
    create_month_schedule(system["admin"], system["positions"]["Magazynier"], today.year, today.month, range(5), time(8), time(16))
    task = save_task(system["admin"], dict(title="Przygotowanie zamówienia", description="Opis testowy",
        position_id=system["positions"]["Magazynier"], estimated_minutes=60, deadline=utcnow() + timedelta(days=1), priority="HIGH"))
    start_work(system["actors"][0])
    start_task(system["actors"][0], task)
    login = LoginWindow()
    for actor in (system["admin"], system["actors"][0]):
        window = MainWindow(actor, login)
        assert window.timer.interval() == 1000
        assert not any(b.text() == "Odśwież" for b in window.findChildren(QPushButton))
        window.show()
        app.processEvents()
        assert window.sidebar.y() == 0
        assert window.sidebar.height() == window.centralWidget().height()
        header = window.findChild(QWidget, 'appHeader')
        assert header.x() == window.sidebar.width()
        for index in range(window.pages.count()):
            window.sidebar.setCurrentRow(index)
            window.pages.currentWidget().refresh()
            assert window.header_title.text() == window.pages.currentWidget().page_title
            app.processEvents()
        window.sidebar.setCurrentRow(0)
        dashboard = window.pages.widget(0)
        for index in range(dashboard.chart_kind.count()):
            dashboard.chart_kind.setCurrentIndex(index)
            dashboard.refresh()
        dashboard.chart_kind.setCurrentIndex(0)
        assert dashboard.chart_view.chart().title() == "Godziny pracy w poszczególnych dniach"
        if actor.role == "ADMIN":
            dashboard.employee.setCurrentIndex(1)
            assert len(dashboard.rows) == 1
            dashboard.employee.setCurrentIndex(0)
            employees_page = window.pages.widget(1)
            employees_page.search.setText("Test0")
            assert len(employees_page.rows) == 1
            schedule_page = next(window.pages.widget(i) for i in range(window.pages.count())
                                 if type(window.pages.widget(i)).__name__ == "SchedulePage")
            def select_position(parent, title, label, items, **kwargs):
                assert "Archiwalne" not in items
                return "", False
            monkeypatch.setattr(QInputDialog, "getItem", select_position)
            schedule_page.delete_month()
        else:
            monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
            tasks_page = next(window.pages.widget(i) for i in range(window.pages.count())
                              if type(window.pages.widget(i)).__name__ == "TasksPage")
            tasks_page.tabs.setCurrentIndex(1)
            tasks_page.table.selectRow(0)
            next(b for b in tasks_page.findChildren(QPushButton) if b.text() == "Zakończ moje").click()
            assert not tasks_page.rows
            tasks_page.tabs.setCurrentIndex(2)
            assert len(tasks_page.rows) == 1
            assert tasks_page.rows[0]["task"].id == task
            assert not tasks_page.start_button.isEnabled()
            profile_page = window.pages.widget(window.pages.count() - 1)
            profile_page.refresh()
            assert profile_page.fields["Imię"].text() == "Test0"
            assert profile_page.fields["E-mail"].text() == "test0@example.com"
            work_page = next(window.pages.widget(i) for i in range(window.pages.count())
                             if type(window.pages.widget(i)).__name__ == "WorkTimePage")
            work_page.toggle.click()
            assert get_active_work(actor) is None
        if actor.role == "ADMIN" and os.environ.get("WMS_SCREENSHOT"):
            app.processEvents()
            window.grab().save(os.environ["WMS_SCREENSHOT"])
        window.close()
        window.deleteLater()
        app.processEvents()
    admin = system["admin"]
    for dialog in (EmployeeDialog(admin), EmployeeDialog(admin, list_employees(admin)[0]), TaskDialog(admin),
                   ScheduleDialog(admin, today.year, today.month, bulk=True),
                   ScheduleDialog(admin, today.year, today.month), AbsenceDialog(admin)):
        dialog.show()
        app.processEvents()
        assert dialog.isVisible()
        if isinstance(dialog, EmployeeDialog):
            assert dialog.position.findText("Archiwalne") == -1
            assert dialog.department.findText("Archiwalne") == -1
        dialog.close()
    login.close()
    assert not signal_errors
