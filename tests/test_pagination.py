import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from app.ui.common import TablePage


def test_paging_sorts_and_filters_all_records():
    app = QApplication.instance() or QApplication([])
    host = QWidget()
    page = TablePage(host, 'Test', ['ID', 'Stanowisko'])
    page.rows = [{'id': i} for i in range(1, 1001)]
    values = [[i, 'IT' if i % 2 else 'HR'] for i in range(1, 1001)]
    page.fill(values)
    assert page.table.rowCount() == 50
    page.table.horizontalHeader().setSortIndicator(0, Qt.SortOrder.DescendingOrder)
    assert page.table.item(0, 0).text() == '1000'
    page.change_table_page(1)
    page.table.selectRow(0)
    assert page.selected()['id'] == 950
    page.fill(values)
    assert page.selected()['id'] == 950
    page.filters[1].setCurrentIndex(page.filters[1].findData('IT'))
    assert page.table.item(0, 0).text() == '999'
    assert 'Wyników: 500' in page.page_info.text()
    page.page_size.setCurrentIndex(page.page_size.findData(100))
    assert page.table.rowCount() == 100
    page.table_search.setText('999')
    assert page.table.rowCount() == 1
    page.table.selectRow(0)
    assert page.selected()['id'] == 999
    page.close()


def test_counter_update_preserves_items_selection_and_filter_options():
    app = QApplication.instance() or QApplication([])
    host = QWidget()
    page = TablePage(host, 'Test', ['ID', 'Stanowisko', 'Czas'])
    page.rows = [{'id': 1}, {'id': 2}]
    page.fill([[1, 'IT', '01:00:00'], [2, 'HR', '02:00:00']])
    page.table.selectRow(0)
    item = page.table.item(0, 2)
    options_changed = []
    page.filters[1].model().modelReset.connect(lambda: options_changed.append(True))
    page.fill([[1, 'IT', '01:00:01'], [2, 'HR', '02:00:00']])
    assert page.table.item(0, 2) is item
    assert item.text() == '01:00:01'
    assert page.selected()['id'] == 1
    assert not options_changed
    page.table.horizontalHeader().setSortIndicator(2, Qt.SortOrder.AscendingOrder)
    page.fill([[1, 'IT', '03:00:00'], [2, 'HR', '02:00:00']])
    assert page.table.item(0, 0).text() == '2'
    page.close()
