from pathlib import Path

from PySide6.QtCore import QObject, QSettings, Qt, Signal, Slot
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QComboBox, QProxyStyle, QStyle


class ApplicationStyle(QProxyStyle):
    def drawPrimitive(self, element, option, painter, widget=None):
        if element != QStyle.PrimitiveElement.PE_FrameFocusRect:
            super().drawPrimitive(element, option, painter, widget)


class ThemeManager(QObject):
    changed = Signal()

    def __init__(self, app, settings=None):
        super().__init__(app)
        self.app = app
        self.settings = settings if settings is not None else QSettings()
        self.mode = self.settings.value('appearance/theme', 'system')
        if self.mode not in {'system', 'light', 'dark'}:
            self.mode = 'system'
        app.setStyle(ApplicationStyle('Fusion'))
        self.base_palette = QPalette(app.palette())
        self.stylesheet = (Path(__file__).parent.parent / 'resources/styles/main.qss').read_text(encoding='utf-8')
        app.styleHints().colorSchemeChanged.connect(self.system_changed)
        self.apply()

    def system_changed(self, _scheme):
        if self.mode == 'system':
            self.apply()

    def set_mode(self, mode):
        if mode not in {'system', 'light', 'dark'} or mode == self.mode:
            return
        self.mode = mode
        self.settings.setValue('appearance/theme', mode)
        self.apply()

    def apply(self):
        dark = self.mode == 'dark' or (self.mode == 'system' and
            self.app.styleHints().colorScheme() == Qt.ColorScheme.Dark)
        self.app.setProperty('darkTheme', dark)
        colors = {
            '#262626': '#ededee', '#f5f5f5': '#141416', 'white': '#1b1b1d',
            '#d4d4d4': '#3c3c42', '#f0f0f0': '#202023', '#dedede': '#303034',
            '#e5e5e5': '#303034', '#d9d9d9': '#35353b', '#171717': '#fafafa',
            '#e8e8e8': '#252528', '#245fcb': '#3878ed', '#194fae': '#2867d8',
            '#b8b8b8': '#38383e', '#ececec': '#19191b', '#252525': '#d7d7dc',
            '#e1e1e1': '#101012', '#707078': '#aaaab2', '#85858c': '#898993',
        }
        style = self.stylesheet
        if dark:
            import re
            style = re.sub('|'.join(re.escape(key) for key in colors), lambda m: colors[m[0]], style)
            # Accent buttons and selected tabs need light text, not the surface color.
            style += '\nQPushButton, QTabBar::tab:selected { color: #ffffff; }\n'
        palette = QPalette(self.base_palette)
        for role, light, night in [
            (QPalette.ColorRole.Window, '#f5f5f5', '#121212'),
            (QPalette.ColorRole.WindowText, '#262626', '#e5e5e5'),
            (QPalette.ColorRole.Base, '#ffffff', '#202020'),
            (QPalette.ColorRole.AlternateBase, '#f0f0f0', '#292929'),
            (QPalette.ColorRole.Text, '#262626', '#e5e5e5'),
            (QPalette.ColorRole.Button, '#e8e8e8', '#303030'),
            (QPalette.ColorRole.ButtonText, '#262626', '#e5e5e5'),
            (QPalette.ColorRole.Highlight, '#245fcb', '#3b82f6'),
            (QPalette.ColorRole.HighlightedText, '#ffffff', '#ffffff'),
            (QPalette.ColorRole.ToolTipBase, '#ffffff', '#202020'),
            (QPalette.ColorRole.ToolTipText, '#262626', '#e5e5e5'),
        ]:
            palette.setColor(role, QColor(night if dark else light))
        self.app.setPalette(palette)
        icons = (Path(__file__).parent.parent / 'resources/icons').as_posix()
        style += f'''
QAbstractSpinBox {{ padding-right: 28px; }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    width: 24px;
    border-left: 1px solid {'#525252' if dark else '#d4d4d4'};
    background: {'#303030' if dark else '#e8e8e8'};
}}
QAbstractSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; }}
QAbstractSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; }}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{
    background: {'#454545' if dark else '#d9d9d9'};
}}
QAbstractSpinBox::up-arrow {{ image: url("{icons}/chevron-up.svg"); width: 12px; height: 8px; }}
QAbstractSpinBox::down-arrow {{ image: url("{icons}/chevron-down.svg"); width: 12px; height: 8px; }}
QComboBox {{ padding-right: 36px; }}
QComboBox::drop-down {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 30px;
    border-left: 1px solid {'#525252' if dark else '#d4d4d4'};
    border-top-right-radius: 5px;
    border-bottom-right-radius: 5px;
    background: {'#303030' if dark else '#e8e8e8'};
}}
QComboBox::drop-down:hover, QComboBox::drop-down:on {{
    background: {'#454545' if dark else '#d9d9d9'};
}}
QComboBox::down-arrow {{ image: url("{icons}/chevron-down.svg"); width: 12px; height: 8px; }}
QComboBox QAbstractItemView {{
    background: {'#202020' if dark else '#ffffff'};
    color: {'#e5e5e5' if dark else '#262626'};
    border: 1px solid {'#525252' if dark else '#d4d4d4'};
    border-radius: 5px;
    padding: 4px;
    outline: none;
    selection-background-color: {'#3b82f6' if dark else '#245fcb'};
    selection-color: #ffffff;
}}
QComboBox QAbstractItemView::item {{
    min-height: 30px;
    padding: 4px 10px;
    border-radius: 3px;
}}
QComboBox QAbstractItemView::item:hover {{ background: {'#383838' if dark else '#f0f0f0'}; }}
QComboBox QAbstractItemView::item:selected {{
    background: {'#3b82f6' if dark else '#245fcb'};
    color: #ffffff;
}}
QScrollBar:vertical {{
    background: {'#202020' if dark else '#f0f0f0'};
    width: 12px;
    margin: 2px;
    border: none;
}}
QScrollBar:horizontal {{
    background: {'#202020' if dark else '#f0f0f0'};
    height: 12px;
    margin: 2px;
    border: none;
}}
QScrollBar::handle {{
    background: {'#606060' if dark else '#b0b0b0'};
    border-radius: 4px;
    min-height: 28px;
    min-width: 28px;
}}
QScrollBar::handle:hover {{ background: {'#808080' if dark else '#909090'}; }}
QScrollBar::handle:pressed {{ background: {'#a0a0a0' if dark else '#707070'}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; border: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
'''
        self.app.setStyleSheet(style)
        self.changed.emit()


def theme_selector(parent):
    app = QApplication.instance()
    manager = getattr(app, 'theme_manager', None)
    if manager is None:
        app.theme_manager = manager = ThemeManager(app)
    return ThemeSelector(manager, parent)


class ThemeSelector(QComboBox):
    def __init__(self, manager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.setAccessibleName('Motyw aplikacji')
        self.setToolTip('Motyw aplikacji')
        for label, mode in [('Motyw: systemowy', 'system'), ('Motyw: jasny', 'light'), ('Motyw: ciemny', 'dark')]:
            self.addItem(label, mode)
        self.sync()
        self.currentIndexChanged.connect(self.select_mode)
        manager.changed.connect(self.sync)

    @Slot()
    def select_mode(self):
        self.manager.set_mode(self.currentData())

    @Slot()
    def sync(self):
        self.blockSignals(True)
        self.setCurrentIndex(self.findData(self.manager.mode))
        self.blockSignals(False)
