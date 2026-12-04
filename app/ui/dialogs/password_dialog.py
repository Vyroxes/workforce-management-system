from PySide6.QtWidgets import QLabel, QLineEdit

from app.logic.auth import change_password, reset_password
from app.ui.common import FormDialog, guarded


class PasswordDialog(FormDialog):
    def __init__(self, actor, parent=None, employee_id=None):
        super().__init__("Zmiana hasła" if employee_id is None else "Reset hasła pracownika", parent)
        self.actor, self.employee_id = actor, employee_id
        self.result_actor = None
        self.old = QLineEdit()
        self.new = QLineEdit()
        self.repeat = QLineEdit()
        for field in (self.old, self.new, self.repeat):
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setMaxLength(128)
        if employee_id is None:
            self.form.addRow("Aktualne hasło", self.old)
        self.form.addRow("Nowe hasło", self.new)
        self.form.addRow("Powtórz hasło", self.repeat)
        label = QLabel("Użyj 12–128 znaków. Możesz użyć długiej frazy.\nPo resecie pracownik musi ustawić własne hasło.")
        label.setWordWrap(True)
        self.form.addRow(label)
        self.add_buttons()

    @guarded
    def save(self):
        if self.new.text() != self.repeat.text():
            raise ValueError("Hasła nie są takie same.")
        if self.employee_id is None:
            self.result_actor = change_password(self.actor, self.old.text(), self.new.text())
        else:
            reset_password(self.actor, self.employee_id, self.new.text())
        self.accept()
