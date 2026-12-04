from datetime import timedelta
from PySide6.QtWidgets import QLineEdit, QPlainTextEdit, QSpinBox

from app.logic.employees import list_catalog
from app.logic.tasks import save_task
from app.ui.common import FormDialog, combo, datetime_edit, datetime_value, guarded, select_data
from app.utils.datetime_utils import utcnow


class TaskDialog(FormDialog):
    def __init__(self, actor, task=None, parent=None):
        super().__init__("Edycja zadania" if task else "Nowe zadanie", parent)
        self.actor, self.task = actor, task
        self.title = QLineEdit(task.title if task else "")
        self.title.setMaxLength(160)
        self.description = QPlainTextEdit(task.description if task else "")
        self.description.setMaximumHeight(140)
        self.minutes = QSpinBox()
        self.minutes.setRange(1, 100000)
        self.minutes.setValue(task.estimated_minutes if task else 60)
        self.deadline = datetime_edit(task.deadline if task else utcnow() + timedelta(days=1))
        self.priority = combo([("Niski", "LOW"), ("Średni", "MEDIUM"), ("Wysoki", "HIGH")])
        self.position = combo([(p.name, p.id) for p in list_catalog(actor, "positions")])
        if task:
            select_data(self.priority, task.priority)
            select_data(self.position, task.position_id)
        for label, field in [("Nazwa", self.title), ("Stanowisko", self.position), ("Opis", self.description),
                ("Czas szacowany (min)", self.minutes), ("Termin", self.deadline), ("Priorytet", self.priority)]:
            self.form.addRow(label, field)
        self.add_buttons()

    @guarded
    def save(self):
        save_task(self.actor, {"title": self.title.text(), "description": self.description.toPlainText(),
            "estimated_minutes": self.minutes.value(), "deadline": datetime_value(self.deadline),
            "priority": self.priority.currentData(), "position_id": self.position.currentData()}, self.task.id if self.task else None)
        self.accept()
