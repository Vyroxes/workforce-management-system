from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class StatCard(QFrame):
    def __init__(self, title):
        super().__init__()
        self.setObjectName("statCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)
        caption = QLabel(title)
        caption.setObjectName('statCaption')
        layout.addWidget(caption)
        self.value = QLabel("—")
        self.value.setObjectName("statValue")
        layout.addWidget(self.value)
        self.detail = QLabel()
        self.detail.setObjectName('statDetail')
        layout.addWidget(self.detail)

    def set_value(self, value):
        self.value.setText(str(value))
