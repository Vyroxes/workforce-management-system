from datetime import timedelta
from PySide6.QtCore import QTime
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QTimeEdit

from app.logic.employees import list_catalog, list_employees
from app.logic.schedules import create_month_schedule, save_schedule
from app.ui.common import FormDialog, combo, confirm, datetime_edit, datetime_value, guarded, select_data
from app.utils.datetime_utils import utcnow


class ScheduleDialog(FormDialog):
    def __init__(self, actor, year, month, entry=None, parent=None, bulk=False):
        super().__init__("Grafik miesięczny stanowiska" if bulk else "Wpis grafiku", parent)
        self.actor, self.year, self.month, self.entry, self.bulk = actor, year, month, entry, bulk
        self.summary = None
        if bulk:
            self.position = combo([(p.name, p.id) for p in list_catalog(actor, "positions")])
            self.form.addRow("Stanowisko", self.position)
            self.form.addRow(QLabel(f"Miesiąc: {year}-{month:02d}"))
            self.start = QTimeEdit(QTime(8, 0))
            self.end = QTimeEdit(QTime(16, 0))
            self.weekdays = []
            days = QHBoxLayout()
            for index, name in enumerate(["Pn", "Wt", "Śr", "Cz", "Pt", "So", "Nd"]):
                box = QCheckBox(name)
                box.setChecked(index < 5)
                self.weekdays.append(box)
                days.addWidget(box)
            self.form.addRow("Dni tygodnia", days)
            self.replace = QCheckBox("Zastąp istniejący grafik tego stanowiska w miesiącu")
            self.form.addRow(self.replace)
            info = QLabel("Nieobecności, dni przed zatrudnieniem i identyczne wpisy są pomijane.\nGodzina końca wcześniejsza od początku oznacza zmianę nocną.")
            info.setWordWrap(True)
            self.form.addRow(info)
        else:
            self.employee = combo([(f"{r['employee'].first_name} {r['employee'].last_name}", r["employee"].id)
                                   for r in list_employees(actor) if r["user"].is_active])
            self.form.addRow("Pracownik", self.employee)
            self.start = datetime_edit(entry.starts_at if entry else utcnow())
            self.end = datetime_edit(entry.ends_at if entry else utcnow() + timedelta(hours=8))
            if entry:
                select_data(self.employee, entry.employee_id)
        self.form.addRow("Początek", self.start)
        self.form.addRow("Koniec", self.end)
        self.add_buttons()

    @guarded
    def save(self):
        if self.bulk:
            if self.replace.isChecked() and not confirm(self, "Zastąpić wpisy miesiąca dla aktywnych pracowników wybranego stanowiska? Poprzednie wpisy pozostaną w historii."):
                return
            self.summary = create_month_schedule(self.actor, self.position.currentData(), self.year, self.month,
                [i for i, box in enumerate(self.weekdays) if box.isChecked()], self.start.time().toPython(), self.end.time().toPython(), self.replace.isChecked())
        else:
            save_schedule(self.actor, self.employee.currentData(), datetime_value(self.start), datetime_value(self.end),
                          self.entry.id if self.entry else None)
        self.accept()
