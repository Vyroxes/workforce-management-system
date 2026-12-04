from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QPushButton, QTabBar, QVBoxLayout

from app.logic.tasks import cancel_task, finish_task, list_tasks, start_task
from app.logic.employees import list_catalog
from app.ui.common import TablePage, combo, confirm, guarded, select_data
from app.ui.dialogs.task_dialog import TaskDialog
from app.utils.datetime_utils import format_datetime, format_duration, utcnow


STATUS = {"TODO": "Do wykonania", "IN_PROGRESS": "W trakcie", "COMPLETED": "Zakończone", "CANCELLED": "Anulowane"}
PRIORITY = {"LOW": "Niski", "MEDIUM": "Średni", "HIGH": "Wysoki"}


class TasksPage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Zadania", ["ID", "Nazwa", "Stanowisko", "Priorytet", "Status", "Wykonuje", "Termin", "Plan (min)", "Czas"])
        self.tabs = QTabBar()
        self.tabs.setExpanding(False)
        if self.actor.role == "ADMIN":
            tabs = [("Wszystkie", "ALL")] + [(v, k) for k, v in STATUS.items()]
            self.position_filter = combo([("Wszystkie stanowiska", None)])
            self.position_filter.currentIndexChanged.connect(lambda: self.refresh())
            self.toolbar.addWidget(self.position_filter)
            self.button("Dodaj", self.add)
            self.edit_button = self.button("Edytuj", self.edit)
            self.cancel_button = self.button("Anuluj zadanie", self.cancel)
        else:
            tabs = [("Dostępne", "TODO"), ("W trakcie — moje i zespołu", "IN_PROGRESS"), ("Zakończone", "COMPLETED")]
            self.start_button = self.button("Rozpocznij", self.start)
            self.finish_button = self.button("Zakończ moje", self.finish)
        for label, status in tabs:
            self.tabs.setTabData(self.tabs.addTab(label), status)
        self.tabs.currentChanged.connect(lambda: self.refresh())
        self.layout.insertWidget(2, self.tabs)
        self.button("Podgląd", self.details)
        self.table.doubleClicked.connect(lambda: self.details())
        self.live = QLabel()
        self.layout.insertWidget(3, self.live)
        self.loaded_at = utcnow()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)

    @guarded
    def refresh(self):
        all_rows = list_tasks(self.actor)
        if self.actor.role == "ADMIN":
            options = [("Wszystkie stanowiska", None)] + [(p.name, p.id) for p in list_catalog(self.actor, "positions")]
            current = [(self.position_filter.itemText(i), self.position_filter.itemData(i)) for i in range(self.position_filter.count())]
            if options != current:
                selected = self.position_filter.currentData()
                self.position_filter.blockSignals(True)
                self.position_filter.clear()
                for name, position_id in options:
                    self.position_filter.addItem(name, position_id)
                select_data(self.position_filter, selected)
                self.position_filter.blockSignals(False)
            if self.position_filter.currentData() is not None:
                all_rows = [r for r in all_rows if r["task"].position_id == self.position_filter.currentData()]
        self.loaded_at = utcnow()
        status = self.tabs.tabData(self.tabs.currentIndex())
        self.rows = [r for r in all_rows if status in {"ALL", r["task"].status}]
        if self.actor.role == "ADMIN":
            self.edit_button.setEnabled(status not in {"COMPLETED", "CANCELLED"})
            self.cancel_button.setEnabled(status not in {"COMPLETED", "CANCELLED"})
        else:
            self.start_button.setEnabled(status == "TODO")
            self.finish_button.setEnabled(status == "IN_PROGRESS")
        self.fill([[r["task"].id, r["task"].title, r["position"], PRIORITY[r["task"].priority], STATUS[r["task"].status],
            r["employee"], format_datetime(r["task"].deadline), r["task"].estimated_minutes, format_duration(r["seconds"])] for r in self.rows])
        active = [r for r in all_rows if r["task"].status == "IN_PROGRESS"]
        self.live.setText(f"Dostępne: {sum(r['task'].status == 'TODO' for r in all_rows)}  •  W trakcie: {len(active)}  •  Lista odświeża się automatycznie.")

    def tick(self):
        if not self.isVisible():
            return
        elapsed = (utcnow() - self.loaded_at).total_seconds()
        for index in range(self.table.rowCount()):
            row = self.rows[self.table.item(index, 0).data(Qt.ItemDataRole.UserRole)]
            if row["task"].status == "IN_PROGRESS":
                self.table.item(index, 8).setText(format_duration(row["seconds"] + elapsed))

    @guarded
    def add(self):
        if TaskDialog(self.actor, parent=self).exec():
            self.refresh()

    @guarded
    def edit(self):
        if TaskDialog(self.actor, self.selected()["task"], self).exec():
            self.refresh()

    @guarded
    def cancel(self):
        task = self.selected()["task"]
        if confirm(self, "Anulować zadanie? Historia i zarejestrowany czas pozostaną zachowane."):
            cancel_task(self.actor, task.id)
            self.refresh()

    @guarded
    def start(self):
        start_task(self.actor, self.selected()["task"].id)
        self.tabs.setCurrentIndex(1)
        self.refresh()

    @guarded
    def finish(self):
        task = self.selected()["task"]
        if confirm(self, f"Potwierdzić wykonanie zadania „{task.title}”?"):
            finish_task(self.actor, task.id)
            self.refresh()

    @guarded
    def details(self):
        row = self.selected()
        task = row["task"]
        dialog = QDialog(self)
        dialog.setWindowTitle("Podgląd zadania")
        dialog.resize(550, 400)
        layout = QVBoxLayout(dialog)
        title = QLabel(task.title)
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        info = QLabel(f"{row['position']} • {PRIORITY[task.priority]} • {STATUS[task.status]}\n"
            f"Wykonuje: {row['employee']}\nTermin: {format_datetime(task.deadline)}\n"
            f"Szacunek: {task.estimated_minutes} min • Czas: {format_duration(row['seconds'])}")
        info.setTextFormat(Qt.TextFormat.PlainText)
        info.setWordWrap(True)
        layout.addWidget(info)
        description = QPlainTextEdit(task.description)
        description.setReadOnly(True)
        layout.addWidget(description)
        if self.actor.role != "ADMIN" and task.status == "TODO":
            button = QPushButton("Rozpocznij zadanie")
            button.clicked.connect(lambda: self.start_from_preview(task.id, dialog))
            layout.addWidget(button)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    @guarded
    def start_from_preview(self, task_id, dialog):
        start_task(self.actor, task_id)
        dialog.accept()
        self.tabs.setCurrentIndex(1)
        self.refresh()
