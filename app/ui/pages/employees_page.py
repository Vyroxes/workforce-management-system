from PySide6.QtWidgets import QLineEdit

from app.logic.employees import deactivate_employee, list_employees
from app.ui.common import TablePage, confirm, guarded
from app.ui.dialogs.employee_dialog import EmployeeDialog
from app.ui.dialogs.password_dialog import PasswordDialog


class EmployeesPage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Pracownicy", ["ID", "Imię i nazwisko", "Login", "Stanowisko", "Dział", "E-mail", "Telefon", "Aktywny"])
        self.search = QLineEdit()
        self.search.setPlaceholderText("Szukaj pracownika…")
        self.search.textChanged.connect(lambda: self.refresh())
        self.toolbar.addWidget(self.search)
        self.button("Dodaj", self.add)
        self.button("Edytuj", self.edit)
        self.button("Reset hasła", self.reset)
        self.button("Dezaktywuj", self.deactivate)
        self.table.doubleClicked.connect(lambda: self.edit())

    @guarded
    def refresh(self):
        search = self.search.text().casefold()
        self.rows = [r for r in list_employees(self.actor) if search in
            f"{r['employee'].first_name} {r['employee'].last_name} {r['user'].login} {r['position']} {r['department']}".casefold()]
        self.fill([[r["employee"].id, f"{r['employee'].first_name} {r['employee'].last_name}", r["user"].login,
            r["position"], r["department"], r["employee"].email, r["employee"].phone, "Tak" if r["user"].is_active else "Nie"] for r in self.rows])

    @guarded
    def add(self):
        if EmployeeDialog(self.actor, parent=self).exec():
            self.refresh()

    @guarded
    def edit(self):
        if EmployeeDialog(self.actor, self.selected(), self).exec():
            self.refresh()

    @guarded
    def reset(self):
        PasswordDialog(self.actor, self, self.selected()["employee"].id).exec()

    @guarded
    def deactivate(self):
        row = self.selected()
        if confirm(self, "Dezaktywować konto? Historia pozostanie zachowana. Aktywna praca zostanie zakończona, a zadanie wróci do kolejki."):
            deactivate_employee(self.actor, row["employee"].id)
            self.refresh()
