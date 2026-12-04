from datetime import date, datetime, time, timedelta
import calendar
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel, QLineEdit, QSpinBox

from app.logic.work_time import correct_work_time, finish_work, get_active_work, list_work_time, start_work
from app.ui.common import FormDialog, TablePage, confirm, month_fields, month_controls, datetime_edit, datetime_value, guarded
from app.utils.datetime_utils import format_datetime, format_duration, overlap_seconds, to_utc, utcnow


class WorkCorrectionDialog(FormDialog):
    def __init__(self, actor, entry, parent):
        super().__init__("Korekta czasu pracy", parent)
        self.actor, self.entry = actor, entry
        self.start = datetime_edit(entry.started_at)
        self.end = datetime_edit(entry.finished_at or utcnow())
        self.note = QLineEdit()
        self.note.setMaxLength(500)
        self.form.addRow("Początek", self.start)
        self.form.addRow("Koniec", self.end)
        self.form.addRow("Powód", self.note)
        self.add_buttons()

    @guarded
    def save(self):
        correct_work_time(self.actor, self.entry.id, datetime_value(self.start), datetime_value(self.end), self.note.text())
        self.accept()


class WorkTimePage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Czas pracy", ["ID", "Pracownik", "Rozpoczęcie", "Zakończenie", "Czas sesji", "Korekta"])
        today = date.today()
        self.year, self.month = month_fields(today)
        self.day = QSpinBox()
        self.day.setRange(1, calendar.monthrange(today.year, today.month)[1])
        self.day.setValue(today.day)
        self.day.setFixedWidth(75)
        self.day.setKeyboardTracking(False)
        self.day.setAccessibleName('Dzień')
        controls = month_controls(self.year, self.month)
        controls.layout().addSpacing(6)
        controls.layout().addWidget(QLabel('Dzień:'))
        controls.layout().addWidget(self.day)
        controls.setFixedWidth(controls.sizeHint().width())
        self.toolbar.addWidget(controls)
        self.toolbar.addStretch()
        self.year.valueChanged.connect(self.date_changed)
        self.month.valueChanged.connect(self.date_changed)
        self.day.valueChanged.connect(lambda: self.refresh())
        self.active = None
        self.clock = QLabel()
        self.clock.setObjectName("clock")
        self.clock.setVisible(self.actor.role != "ADMIN")
        self.layout.insertWidget(2, self.clock)
        self.total = QLabel()
        self.day_total = 0
        self.day_active = []
        self.layout.insertWidget(3, self.total)
        if self.actor.role == "ADMIN":
            self.button("Korekta wpisu", self.correct)
        else:
            self.toggle = self.button("START", self.toggle_work)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)

    def date_changed(self):
        self.day.blockSignals(True)
        self.day.setMaximum(calendar.monthrange(self.year.value(), self.month.value())[1])
        self.day.blockSignals(False)
        self.refresh()

    @guarded
    def refresh(self):
        self.rows = list_work_time(self.actor, self.year.value(), self.month.value())
        self.fill([[r["entry"].id, r["employee"], format_datetime(r["entry"].started_at),
            format_datetime(r["entry"].finished_at), format_duration(((r["entry"].finished_at or utcnow()) - r["entry"].started_at).total_seconds()),
            r["entry"].correction_note or "—"] for r in self.rows])
        if self.actor.role != "ADMIN":
            self.active = get_active_work(self.actor)
            self.toggle.setText("STOP" if self.active else "START")
        day = date(self.year.value(), self.month.value(), self.day.value())
        lower = to_utc(datetime.combine(day, time.min))
        upper = to_utc(datetime.combine(day + timedelta(days=1), time.min))
        self.day_total = sum(overlap_seconds(r["entry"].started_at, r["entry"].finished_at, lower, upper)
                             for r in self.rows if r["entry"].finished_at)
        self.day_active = [(max(r["entry"].started_at, lower), upper) for r in self.rows if not r["entry"].finished_at]
        self.tick()

    def tick(self):
        if not self.isVisible():
            return
        self.clock.setText(f"Aktywna sesja: {format_duration((utcnow() - self.active.started_at).total_seconds())}" if self.active else "Brak aktywnej sesji" if self.actor.role != "ADMIN" else "")
        day = date(self.year.value(), self.month.value(), self.day.value())
        now = utcnow()
        seconds = self.day_total + sum(max(0, (min(now, end) - start).total_seconds()) for start, end in self.day_active)
        self.total.setText(f"Łączny czas w dniu {day}: {format_duration(seconds)}  •  Tabela: sesje z wybranego miesiąca")

    @guarded
    def toggle_work(self):
        if get_active_work(self.actor):
            if not confirm(self, "Czy na pewno zakończyć pracę?"):
                return
            finish_work(self.actor)
        else:
            start_work(self.actor)
        self.refresh()

    @guarded
    def correct(self):
        if WorkCorrectionDialog(self.actor, self.selected()["entry"], self).exec():
            self.refresh()
