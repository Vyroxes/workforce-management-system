from datetime import date, timedelta
from PySide6.QtWidgets import QInputDialog, QLabel, QMessageBox

from app.logic.absences import list_absences
from app.logic.employees import list_catalog
from app.logic.reports import monthly_report
from app.logic.schedules import delete_month_schedule, delete_schedule, list_schedules
from app.ui.common import TablePage, confirm, month_fields, month_controls, guarded
from app.ui.dialogs.schedule_dialog import ScheduleDialog
from app.utils.datetime_utils import format_datetime, format_duration, to_local


class SchedulePage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Grafik", ["ID", "Pracownik", "Początek", "Koniec", "Czas", "Nieobecność"])
        self.year, self.month = month_fields(date.today())
        self.year.valueChanged.connect(lambda: self.refresh())
        self.month.valueChanged.connect(lambda: self.refresh())
        self.toolbar.addWidget(month_controls(self.year, self.month))
        if self.actor.role == "ADMIN":
            self.button("Grafik stanowiska", self.bulk)
            self.button("Dodaj wpis", self.add)
            self.button("Edytuj", self.edit)
            self.button("Usuń", self.delete)
            self.button("Usuń miesiąc stanowiska", self.delete_month)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.layout.insertWidget(2, self.summary)

    @guarded
    def refresh(self):
        year, month = self.year.value(), self.month.value()
        self.rows = list_schedules(self.actor, year, month)
        absences = list_absences(self.actor)
        rows = []
        for row in self.rows:
            entry = row["entry"]
            absent = any(a["absence"].employee_id == entry.employee_id and
                a["absence"].date_from <= to_local(entry.ends_at - timedelta(microseconds=1)).date() and
                a["absence"].date_to >= to_local(entry.starts_at).date() for a in absences)
            rows.append([entry.id, row["employee"], format_datetime(entry.starts_at), format_datetime(entry.ends_at),
                         format_duration((entry.ends_at - entry.starts_at).total_seconds()), "Tak — pomniejsza plan" if absent else "—"])
        self.fill(rows)
        report = monthly_report(self.actor, year, month)
        next_shift = report["next_shift"]
        next_text = f"  •  Bieżąca / następna zmiana: {format_datetime(next_shift.starts_at)} – {format_datetime(next_shift.ends_at)}" if next_shift and self.actor.role != "ADMIN" else ""
        self.summary.setText(f"Plan miesiąca: {format_duration(report['planned'])}  •  Praca: {format_duration(report['actual'])}  •  Bilans: {format_duration(report['balance'])}{next_text}")

    @guarded
    def bulk(self):
        dialog = ScheduleDialog(self.actor, self.year.value(), self.month.value(), parent=self, bulk=True)
        if dialog.exec():
            created, skipped = dialog.summary
            QMessageBox.information(self, "Grafik", f"Utworzono wpisów: {created}. Pominięto: {skipped}.")
            self.refresh()

    @guarded
    def add(self):
        if ScheduleDialog(self.actor, self.year.value(), self.month.value(), parent=self).exec():
            self.refresh()

    @guarded
    def edit(self):
        if ScheduleDialog(self.actor, self.year.value(), self.month.value(), self.selected()["entry"], self).exec():
            self.refresh()

    @guarded
    def delete(self):
        entry = self.selected()["entry"]
        if confirm(self, "Usunąć zaznaczony wpis grafiku?"):
            delete_schedule(self.actor, entry.id)
            self.refresh()

    @guarded
    def delete_month(self):
        positions = list_catalog(self.actor, "positions")
        if not positions:
            raise ValueError("Brak stanowisk.")
        name, ok = QInputDialog.getItem(self, "Usuwanie grafiku miesiąca", "Stanowisko:", [p.name for p in positions], editable=False)
        if not ok:
            return
        if confirm(self, f"Usunąć wpisy rozpoczynające się w miesiącu {self.year.value()}-{self.month.value():02d} dla pracowników stanowiska „{name}”?"):
            position_id = next(p.id for p in positions if p.name == name)
            count = delete_month_schedule(self.actor, position_id, self.year.value(), self.month.value())
            QMessageBox.information(self, "Grafik", f"Usunięto wpisów: {count}.")
            self.refresh()
