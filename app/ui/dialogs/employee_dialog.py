from datetime import date
from PySide6.QtWidgets import QCheckBox, QLabel, QLineEdit

from app.logic.employees import list_catalog, save_employee
from app.ui.common import FormDialog, combo, date_edit, guarded, select_data


class EmployeeDialog(FormDialog):
    def __init__(self, actor, row=None, parent=None):
        super().__init__("Edycja pracownika" if row else "Nowy pracownik", parent)
        self.actor, self.row = actor, row
        self.fields = {}
        employee, user = (row["employee"], row["user"]) if row else (None, None)
        for key, label in [("first_name", "Imię"), ("last_name", "Nazwisko"), ("email", "E-mail"), ("phone", "Telefon"), ("login", "Login")]:
            field = QLineEdit()
            field.setMaxLength(254)
            if row:
                field.setText(user.login if key == "login" else getattr(employee, key))
            self.fields[key] = field
            self.form.addRow(label, field)
        self.birth = date_edit(employee.birth_date if row else date(2000, 1, 1))
        self.hire = date_edit(employee.hire_date if row else date.today())
        self.form.addRow("Data urodzenia", self.birth)
        self.form.addRow("Data zatrudnienia", self.hire)
        self.position = combo([("Wybierz stanowisko", None)] + [(p.name, p.id) for p in list_catalog(actor, "positions")])
        self.department = combo([("Wybierz dział", None)] + [(d.name, d.id) for d in list_catalog(actor, "departments")])
        self.form.addRow("Stanowisko", self.position)
        self.form.addRow("Dział", self.department)
        self.active = QCheckBox("Konto aktywne")
        self.active.setChecked(user.is_active if row else True)
        self.form.addRow(self.active)
        if row:
            select_data(self.position, employee.position_id)
            select_data(self.department, employee.department_id)
            self.form.addRow(QLabel("Hasło zmienisz przyciskiem „Reset hasła” na liście pracowników."))
        else:
            self.password = QLineEdit()
            self.password.setEchoMode(QLineEdit.EchoMode.Password)
            self.password.setMaxLength(128)
            self.form.addRow("Hasło początkowe (min. 12 znaków)", self.password)
        self.add_buttons()

    @guarded
    def save(self):
        values = {key: field.text() for key, field in self.fields.items()}
        values.update(birth_date=self.birth.date().toPython(), hire_date=self.hire.date().toPython(),
            position_id=self.position.currentData(), department_id=self.department.currentData(), is_active=self.active.isChecked())
        if not self.row:
            values["password"] = self.password.text()
        save_employee(self.actor, values, self.row["employee"].id if self.row else None)
        self.accept()
