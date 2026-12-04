from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from app.logic.auth import check_session
from app.ui.common import guarded
from app.ui.pages.absences_page import AbsencesPage
from app.ui.pages.admin_dashboard_page import AdminDashboardPage
from app.ui.pages.audit_page import AuditPage
from app.ui.pages.catalog_page import CatalogPage
from app.ui.pages.employee_dashboard_page import EmployeeDashboardPage
from app.ui.pages.employees_page import EmployeesPage
from app.ui.pages.profile_page import ProfilePage
from app.ui.pages.schedule_page import SchedulePage
from app.ui.pages.tasks_page import TasksPage
from app.ui.pages.work_time_page import WorkTimePage
from app.ui.widgets.sidebar import Sidebar
from app.ui.theme import theme_selector
from app.security.remember_me import forget_session


class MainWindow(QMainWindow):
    def __init__(self, actor, login_window):
        super().__init__()
        self.actor, self.login_window = actor, login_window
        self.setWindowTitle("Workforce Management System")
        self.resize(1400, 900)
        self.setMinimumSize(1050, 700)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.sidebar = Sidebar()
        layout.addWidget(self.sidebar)
        content = QVBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)
        layout.addLayout(content, 1)
        header_widget = QWidget()
        header_widget.setObjectName("appHeader")
        header = QHBoxLayout(header_widget)
        header.setContentsMargins(20, 10, 20, 10)
        header.setSpacing(10)
        self.header_title = QLabel()
        self.header_title.setObjectName("headerTitle")
        header.addWidget(self.header_title)
        header.addStretch()
        header.addWidget(theme_selector(self))
        header.addWidget(QLabel(f"{actor.login}  •  {'Administrator' if actor.role == 'ADMIN' else 'Pracownik'}"))
        logout = QPushButton("Wyloguj")
        logout.clicked.connect(self.logout)
        header.addWidget(logout)
        content.addWidget(header_widget)
        self.pages = QStackedWidget()
        content.addWidget(self.pages, 1)
        entries = [("Dashboard", AdminDashboardPage(self) if actor.role == "ADMIN" else EmployeeDashboardPage(self))]
        if actor.role == "ADMIN":
            entries += [("Pracownicy", EmployeesPage(self)), ("Stanowiska", CatalogPage(self, "positions")),
                        ("Działy", CatalogPage(self, "departments"))]
        entries += [("Grafik", SchedulePage(self)), ("Czas pracy", WorkTimePage(self)),
                    ("Zadania", TasksPage(self)), ("Nieobecności", AbsencesPage(self))]
        if actor.role == "ADMIN":
            entries.append(("Dziennik audytu", AuditPage(self)))
        entries.append(("Moje konto", ProfilePage(self)))
        for name, page in entries:
            self.sidebar.addItem(name)
            self.pages.addWidget(page)
        self.sidebar.currentRowChanged.connect(self.change_page)
        self.sidebar.setCurrentRow(0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.auto_refresh)
        self.timer.start(1000)

    def change_page(self, index):
        self.pages.setCurrentIndex(index)
        page = self.pages.currentWidget()
        if page is not None:
            self.header_title.setText(page.page_title)
        self.refresh()

    @guarded
    def refresh(self):
        check_session(self.actor)
        self.pages.currentWidget().refresh()

    def auto_refresh(self):
        if self.isVisible() and QApplication.activeModalWidget() is None and QApplication.activePopupWidget() is None:
            self.refresh()

    @guarded
    def logout(self):
        forget_session()
        self.timer.stop()
        self.login_window.remember.setChecked(False)
        self.login_window.password.clear()
        self.login_window.show()
        self.close()
