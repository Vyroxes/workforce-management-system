from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QCheckBox, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from app.logic.auth import authenticate_user
from app.ui.common import guarded
from app.ui.dialogs.password_dialog import PasswordDialog
from app.security.remember_me import forget_session, remember_session, restore_session


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Logowanie — Workforce Management System")
        self.setFixedWidth(430)
        self.main_window = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 28, 36, 28)
        layout.addWidget(QLabel("Zaloguj się na swoje konto"))
        layout.addSpacing(16)
        self.login = QLineEdit()
        self.login.setPlaceholderText("Login")
        self.login.setMaxLength(80)
        self.login.setAccessibleName("Login")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Hasło")
        self.password.setAccessibleName("Hasło")
        self.password.setMaxLength(128)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.eye = self.password.addAction(QIcon(), QLineEdit.ActionPosition.TrailingPosition)
        self.eye.setText('Pokaż hasło')
        self.eye.setCheckable(True)
        self.eye.toggled.connect(self.toggle_password)
        self.update_eye()
        layout.addWidget(self.login)
        layout.addWidget(self.password)
        self.remember = QCheckBox('Zapamiętaj mnie')
        layout.addWidget(self.remember)
        self.submit = QPushButton("Zaloguj")
        self.submit.clicked.connect(lambda: self.authenticate())
        self.password.returnPressed.connect(self.authenticate)
        layout.addWidget(self.submit)
        self.setFixedHeight(self.sizeHint().height())
        self.login.setFocus()

    def update_eye(self):
        pixmap = QPixmap(QSize(22, 22))
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(self.password.palette().color(self.password.foregroundRole()), 1.6))
        painter.drawEllipse(2, 6, 18, 10)
        painter.drawEllipse(8, 8, 6, 6)
        if self.eye.isChecked():
            painter.drawLine(3, 3, 19, 19)
        painter.end()
        self.eye.setIcon(QIcon(pixmap))

    def toggle_password(self, visible):
        self.password.setEchoMode(QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password)
        self.eye.setText('Ukryj hasło' if visible else 'Pokaż hasło')
        self.update_eye()

    def changeEvent(self, event):
        super().changeEvent(event)
        if hasattr(self, 'eye'):
            self.update_eye()

    @guarded
    def auto_login(self):
        actor = restore_session()
        if actor:
            self.open_main(actor)

    def open_main(self, actor):
        from app.ui.main_window import MainWindow
        if self.main_window is not None:
            self.main_window.deleteLater()
        self.eye.setChecked(False)
        self.main_window = MainWindow(actor, self)
        self.main_window.show()
        self.hide()

    @guarded
    def authenticate(self):
        self.submit.setEnabled(False)
        try:
            actor = authenticate_user(self.login.text(), self.password.text())
            self.password.clear()
            if actor.must_change_password:
                dialog = PasswordDialog(actor, self)
                dialog.setWindowTitle("Wymagana zmiana hasła")
                if not dialog.exec():
                    return
                actor = dialog.result_actor
            if self.remember.isChecked():
                try:
                    remember_session(actor)
                except OSError as error:
                    raise ValueError('Nie udało się bezpiecznie zapamiętać sesji. Spróbuj ponownie lub odznacz „Zapamiętaj mnie”.') from error
            else:
                forget_session()
            self.open_main(actor)
        finally:
            self.submit.setEnabled(True)
