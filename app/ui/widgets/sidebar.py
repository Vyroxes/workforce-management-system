from PySide6.QtWidgets import QListWidget


class Sidebar(QListWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setMouseTracking(True)
        self.setFixedWidth(210)
        self.setSpacing(3)
