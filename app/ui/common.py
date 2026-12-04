import logging
from functools import wraps
import re

from PySide6.QtCore import QDate, QDateTime, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QSpinBox, QComboBox, QDateEdit, QDateTimeEdit, QDialog,
    QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QMessageBox, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.logic.auth import SessionExpired
from app.utils.datetime_utils import to_local, to_utc


def guarded(function):
    @wraps(function)
    def wrapper(self, *args, **kwargs):
        try:
            return function(self, *args, **kwargs)
        except SessionExpired as error:
            QMessageBox.warning(self, "Sesja", str(error))
            window = self.window()
            if hasattr(window, "logout"):
                window.logout()
        except ValueError as error:
            QMessageBox.warning(self, "Sprawdź dane", str(error))
        except SQLAlchemyError:
            logging.getLogger("wms").exception("Database operation failed")
            QMessageBox.critical(self, "Błąd bazy", "Nie udało się zapisać lub odczytać danych. Spróbuj ponownie.")
    return wrapper


def confirm(parent, text):
    return QMessageBox.question(parent, "Potwierdzenie", text,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes


def combo(items):
    box = QComboBox()
    for label, value in items:
        box.addItem(str(label), value)
    return box


def select_data(box, value):
    index = box.findData(value)
    if index >= 0:
        box.setCurrentIndex(index)


def date_edit(value):
    widget = QDateEdit(QDate(value.year, value.month, value.day))
    widget.setCalendarPopup(True)
    widget.setDisplayFormat("yyyy-MM-dd")
    return widget


def month_fields(value):
    year = QSpinBox()
    year.setRange(1900, 9999)
    year.setValue(value.year)
    year.setAccessibleName('Rok')
    year.setToolTip('Rok')
    year.setFixedWidth(105)
    month = QSpinBox()
    month.setRange(1, 12)
    month.setValue(value.month)
    month.setWrapping(True)
    month.setAccessibleName('Miesiąc')
    month.setToolTip('Miesiąc (1-12)')
    month.setFixedWidth(75)
    for field in (year, month):
        field.setKeyboardTracking(False)
    return year, month


def month_controls(year, month):
    widget = QWidget()
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    layout.addWidget(QLabel('Rok:'))
    layout.addWidget(year)
    layout.addSpacing(6)
    layout.addWidget(QLabel('Miesiąc:'))
    layout.addWidget(month)
    width = year.width() + month.width() + 30
    for index in (0, 3):
        label = layout.itemAt(index).widget()
        label.setFixedWidth(label.sizeHint().width())
        width += label.width()
    widget.setFixedWidth(width)
    return widget


def datetime_edit(value):
    widget = QDateTimeEdit(QDateTime(to_local(value)))
    widget.setCalendarPopup(True)
    widget.setDisplayFormat("yyyy-MM-dd HH:mm")
    return widget


def datetime_value(widget):
    return to_utc(widget.dateTime().toPython().replace(tzinfo=None))


class FormDialog(QDialog):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(460)
        self.layout = QVBoxLayout(self)
        self.form = QFormLayout()
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.layout.addLayout(self.form)

    def add_buttons(self):
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Zapisz")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Anuluj")
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        self.layout.addWidget(buttons)


def table_sort_key(text):
    value = str(text).replace('−', '-')
    if re.fullmatch(r'-?\d+:\d{2}:\d{2}', value):
        hours, minutes, seconds = map(int, value.lstrip('-').split(':'))
        return (0, (-1 if value.startswith('-') else 1) * (hours*3600+minutes*60+seconds))
    if re.fullmatch(r'-?\d+(?:\.\d+)?', value):
        return (0, float(value))
    return (1, value.casefold())


class TablePage(QWidget):
    def __init__(self, window, title, headers):
        super().__init__()
        self.host = window
        self.page_title = title
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        heading.setIndent(0)
        heading.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.layout.addWidget(heading)
        heading.hide()
        self.toolbar = QHBoxLayout()
        self.layout.addLayout(self.toolbar)
        self.table = QTableWidget(0, len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.layout.addWidget(self.table)
        self.rows = []
        self.table.setSortingEnabled(False)
        self.table.horizontalHeader().setSortIndicator(0, Qt.SortOrder.AscendingOrder)
        self.table.horizontalHeader().setMouseTracking(True)
        self.table.horizontalHeader().setSortIndicatorShown(True)
        self.table.horizontalHeader().setSectionsClickable(True)
        self.table.horizontalHeader().sortIndicatorChanged.connect(lambda *_: self.render_page())
        self._values = []
        self._page = 0
        self.filters = {}
        filter_layout = QHBoxLayout()
        self.layout.addLayout(filter_layout)
        self.table_search = QLineEdit()
        self.table_search.setPlaceholderText('Filtruj tabelę…')
        self.table_search.textChanged.connect(self.filter_table)
        filter_layout.addWidget(self.table_search)
        for column, name in enumerate(headers):
            if name in {'Stanowisko', 'Dział', 'Aktywny', 'Aktywne', 'Typ', 'Priorytet', 'Status', 'Pracownik'}:
                box = combo([(f'{name}: wszystkie', None)])
                box.currentIndexChanged.connect(self.filter_table)
                filter_layout.addWidget(box)
                self.filters[column] = box

        pagination = QHBoxLayout()
        self.page_size = combo([(str(n), n) for n in (25, 50, 100, 200)])
        self.page_size.setCurrentIndex(1)
        self.page_size.currentIndexChanged.connect(self.filter_table)
        pagination.addWidget(QLabel('Wierszy na stronę:'))
        pagination.addWidget(self.page_size)
        pagination.addStretch()
        self.page_info = QLabel()
        pagination.addWidget(self.page_info)
        self.previous_page = QPushButton('Poprzednia')
        self.next_page = QPushButton('Następna')
        self.previous_page.clicked.connect(lambda: self.change_table_page(-1))
        self.next_page.clicked.connect(lambda: self.change_table_page(1))
        pagination.addWidget(self.previous_page)
        pagination.addWidget(self.next_page)
        self.layout.addLayout(pagination)


    @property
    def actor(self):
        return self.host.actor

    def button(self, text, callback):
        button = QPushButton(text)
        button.clicked.connect(lambda: callback())
        self.toolbar.addWidget(button)
        return button

    def filter_table(self):
        self._page = 0
        self.render_page()

    def change_table_page(self, delta):
        self._page += delta
        self.render_page()

    def fill(self, rows):
        rows = [list(map(str, values)) for values in rows]
        if rows == self._values:
            return
        changed_columns = set()
        same_records = len(rows) == len(self._values) and all(
            old[0] == new[0] for old, new in zip(self._values, rows))
        if same_records:
            changed_columns = {col for old, new in zip(self._values, rows)
                               for col, value in enumerate(new) if old[col] != value}
        sort_column = self.table.horizontalHeader().sortIndicatorSection()
        if same_records and not self.table_search.text() and not changed_columns.intersection(self.filters) and sort_column not in changed_columns:
            self._values = rows
            # Counters change every second; update cells without rebuilding selection or filters.
            for row in range(self.table.rowCount()):
                index = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
                for col in changed_columns:
                    item = self.table.item(row, col)
                    value = rows[index][col]
                    if item.text() != value:
                        item.setText(value)
                        item.setToolTip(value)
            return
        self._values = rows
        for col, box in self.filters.items():
            selected = box.currentData()
            title = self.table.horizontalHeaderItem(col).text()
            options = sorted({values[col] for values in rows}, key=str.casefold)
            box.blockSignals(True)
            box.clear()
            box.addItem(f'{title}: wszystkie', None)
            for value in options:
                box.addItem(value, value)
            select_data(box, selected)
            box.blockSignals(False)
        self.render_page()

    def render_page(self):
        if not hasattr(self, 'page_size'):
            return
        query = self.table_search.text().casefold()
        indices = [i for i, values in enumerate(self._values)
                   if query in ' '.join(values).casefold()
                   and all(box.currentData() is None or values[col] == box.currentData()
                           for col, box in self.filters.items())]
        header = self.table.horizontalHeader()
        col = header.sortIndicatorSection()
        indices.sort(key=lambda i: table_sort_key(self._values[i][max(0, col)]),
                     reverse=header.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder)
        size = self.page_size.currentData()
        pages = max(1, (len(indices) + size - 1) // size)
        self._page = max(0, min(self._page, pages - 1))
        visible = indices[self._page*size:(self._page+1)*size]
        selected = self.table.item(self.table.currentRow(), 0)
        selected_key = selected.text() if selected else None
        scroll = self.table.verticalScrollBar().value()
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(visible))
        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)
        for row, index in enumerate(visible):
            for column, value in enumerate(self._values[index]):
                item = self.table.item(row, column)
                if item is None:
                    item = QTableWidgetItem(value)
                    self.table.setItem(row, column, item)
                elif item.text() != value:
                    item.setText(value)
                item.setToolTip(value)
                item.setData(Qt.ItemDataRole.UserRole, index)
            if self._values[index][0] == selected_key:
                self.table.selectRow(row)
        self.table.verticalScrollBar().setValue(scroll)
        self.table.setUpdatesEnabled(True)
        self.page_info.setText(f'Strona {self._page+1} z {pages} | Wyników: {len(indices)}')
        self.previous_page.setEnabled(self._page > 0)
        self.next_page.setEnabled(self._page+1 < pages)

    def selected(self):
        item = self.table.item(self.table.currentRow(), 0)
        if item is None:
            raise ValueError('Najpierw zaznacz wiersz.')
        return self.rows[item.data(Qt.ItemDataRole.UserRole)]
