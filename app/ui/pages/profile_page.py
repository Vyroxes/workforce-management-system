from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.logic.employees import get_profile
from app.ui.common import guarded
from app.ui.dialogs.password_dialog import PasswordDialog


class ProfilePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.host = window
        self.page_title = "Moje konto"
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        title = QLabel("Moje konto")
        title.setObjectName("pageTitle")
        title.setIndent(0)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(title)
        title.hide()
        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.fields = {}
        layout.addLayout(self.form)
        button = QPushButton("Zmień hasło")
        button.clicked.connect(lambda: self.change())
        layout.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()

    @guarded
    def refresh(self):
        for name, value in get_profile(self.host.actor).items():
            if name not in self.fields:
                label = QLabel()
                label.setTextFormat(Qt.TextFormat.PlainText)
                label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                label.setWordWrap(True)
                self.form.addRow(name, label)
                self.fields[name] = label
            self.fields[name].setText(value)

    @guarded
    def change(self):
        dialog = PasswordDialog(self.host.actor, self)
        if dialog.exec():
            self.host.actor = dialog.result_actor
