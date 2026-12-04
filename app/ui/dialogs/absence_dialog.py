from datetime import date
from PySide6.QtWidgets import QLabel, QLineEdit

from app.logic.absences import save_absence
from app.logic.employees import list_employees
from app.ui.common import FormDialog, combo, date_edit, guarded, select_data


class AbsenceDialog(FormDialog):
    def __init__(self, actor, absence=None, parent=None):
        super().__init__("Nieobecność", parent)
        self.actor, self.absence = actor, absence
        self.employee = combo([(f"{r['employee'].first_name} {r['employee'].last_name}", r["employee"].id) for r in list_employees(actor)])
        self.kind = combo([("Urlop", "VACATION"), ("Zwolnienie chorobowe", "SICK_LEAVE"), ("Inna", "OTHER")])
        self.start = date_edit(absence.date_from if absence else date.today())
        self.end = date_edit(absence.date_to if absence else date.today())
        self.note = QLineEdit(absence.note if absence else "")
        self.note.setMaxLength(500)
        if absence:
            select_data(self.employee, absence.employee_id)
            select_data(self.kind, absence.type)
        for label, field in [("Pracownik", self.employee), ("Typ", self.kind), ("Od", self.start), ("Do (włącznie)", self.end), ("Notatka", self.note)]:
            self.form.addRow(label, field)
        self.form.addRow(QLabel("Nieobecność jest uwzględniana w grafiku i bilansie godzin."))
        self.add_buttons()

    @guarded
    def save(self):
        save_absence(self.actor, {"employee_id": self.employee.currentData(), "type": self.kind.currentData(),
            "date_from": self.start.date().toPython(), "date_to": self.end.date().toPython(), "note": self.note.text()},
            self.absence.id if self.absence else None)
        self.accept()
