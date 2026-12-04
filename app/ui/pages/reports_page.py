from collections import Counter
from datetime import date
from html import escape

from PySide6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QValueAxis
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QCursor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QGraphicsSimpleTextItem, QHBoxLayout, QLabel, QSizePolicy

from app.logic.employees import list_employees
from app.logic.reports import monthly_report
from app.ui.common import TablePage, combo, month_fields, month_controls, guarded, select_data
from app.ui.widgets.stat_card import StatCard
from app.utils.datetime_utils import format_datetime, format_duration


class ChartView(QChartView):
    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.tooltip = QLabel(self.viewport())
        self.tooltip.setObjectName('chartTooltip')
        self.tooltip.setTextFormat(Qt.TextFormat.RichText)
        self.tooltip.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.tooltip.hide()
        self.bar_regions = []

    def update_tooltip(self):
        point = self.mapToScene(self.viewport().mapFromGlobal(QCursor.pos()))
        chart_point = self.chart().mapFromScene(point)
        for rect, text in self.bar_regions:
            if rect.contains(chart_point) and self.viewport().underMouse():
                self.show_bar_tooltip(text)
                return
        self.tooltip.hide()

    def show_bar_tooltip(self, text):
        self.tooltip.setText(text)
        self.tooltip.adjustSize()
        self.move_tooltip()
        self.tooltip.show()
        self.tooltip.raise_()

    def move_tooltip(self):
        point = self.viewport().mapFromGlobal(QCursor.pos())
        x, y = point.x() + 16, point.y() + 18
        if x + self.tooltip.width() > self.viewport().width():
            x = point.x() - self.tooltip.width() - 12
        if y + self.tooltip.height() > self.viewport().height():
            y = point.y() - self.tooltip.height() - 12
        self.tooltip.move(max(0, x), max(0, y))

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        self.update_tooltip()

    def leaveEvent(self, event):
        self.tooltip.hide()
        super().leaveEvent(event)


class ReportsPage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Dashboard i statystyki", ["Pracownik", "Stanowisko", "Dział", "Wiek", "Plan", "Praca", "Bilans miesiąca", "Zadania", "Czas zadań"])
        self.year, self.month = month_fields(date.today())
        self.year.valueChanged.connect(lambda: self.refresh())
        self.month.valueChanged.connect(lambda: self.refresh())
        self.toolbar.addWidget(month_controls(self.year, self.month))
        self.employee = combo([("Wszyscy pracownicy", None)])
        if self.actor.role == "ADMIN":
            self.toolbar.addWidget(self.employee)
            self.employee.currentIndexChanged.connect(lambda: self.refresh())
        self.position_filter = combo([('Wszystkie stanowiska', None)])
        self.department_filter = combo([('Wszystkie działy', None)])
        if self.actor.role == 'ADMIN':
            self.toolbar.addWidget(self.position_filter)
            self.toolbar.addWidget(self.department_filter)
            self.position_filter.currentIndexChanged.connect(lambda: self.refresh())
            self.department_filter.currentIndexChanged.connect(lambda: self.refresh())
        self.chart_kind = combo([("Godziny dziennie", "hours"), ("Wykonane zadania", "tasks"),
            ("Godziny pracowników", "employee_hours"), ("Bilans godzin pracowników", "balance"),
            ("Osoby na stanowiskach", "positions"), ("Osoby w działach", "departments"), ("Wiek pracowników", "ages")]
            if self.actor.role == "ADMIN" else [("Godziny dziennie", "hours"), ("Wykonane zadania", "tasks")])
        self.toolbar.addWidget(self.chart_kind)
        for field in (self.employee, self.position_filter, self.department_filter, self.chart_kind):
            field.setMinimumWidth(80)
            field.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            field.currentTextChanged.connect(field.setToolTip)
            field.setToolTip(field.currentText())
        self.chart_kind.currentIndexChanged.connect(lambda: self.refresh())
        self.cards = {}
        cards = QHBoxLayout()
        for key, title in [("active_count", "Aktywne osoby"), ("completed_count", "Zakończone zadania"),
                ("actual", "Przepracowano"), ("balance", "Bilans miesiąca")]:
            card = StatCard(title)
            cards.addWidget(card)
            self.cards[key] = card
        for key, detail in [('active_count', 'Aktywne konta pracowników'), ('completed_count', 'W wybranym miesiącu'),
                            ('actual', 'Rzeczywisty czas pracy'), ('balance', 'Praca minus cały plan miesiąca')]:
            self.cards[key].detail.setText(detail)
        self.cards['completed_count'].setProperty('accent', True)
        self.layout.insertLayout(2, cards)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setObjectName('reportNote')
        self.layout.insertWidget(3, self.note)
        self.chart_view = ChartView()
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setMinimumHeight(240)
        self.layout.insertWidget(4, self.chart_view, 2)
        self.table.setMinimumHeight(140)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        manager = getattr(QApplication.instance(), 'theme_manager', None)
        if manager:
            manager.changed.connect(self.apply_chart_theme)

    def apply_chart_theme(self):
        dark = bool(QApplication.instance().property('darkTheme'))
        self.chart_view.chart().setTheme(QChart.ChartTheme.ChartThemeDark if dark else QChart.ChartTheme.ChartThemeLight)
        chart = self.chart_view.chart()
        chart.setBackgroundBrush(QColor('#1b1b1d' if dark else '#ffffff'))
        chart.setTitleFont(QFont('Segoe UI', 12, QFont.Weight.DemiBold))
        chart.setTitleBrush(QColor('#ededee' if dark else '#262626'))
        chart.legend().setFont(QFont('Segoe UI', 10))
        chart.legend().setLabelColor(QColor('#aaaab0' if dark else '#64646b'))
        for axis in chart.axes():
            axis.setLabelsFont(QFont('Segoe UI', 9))
            axis.setLabelsColor(QColor('#aaaab0' if dark else '#64646b'))
            axis.setLinePen(QPen(QColor('#39393d' if dark else '#dedede')))
            if axis.orientation() == Qt.Orientation.Horizontal:
                axis.setGridLineVisible(False)
            else:
                axis.setGridLinePen(QPen(QColor('#303034' if dark else '#eeeeee'), 1, Qt.PenStyle.DotLine))
        for series in chart.series():
            for index, bar in enumerate(series.barSets()):
                color = QColor(('#548fff', '#aaaab4')[index % 2] if dark else ('#245fcb', '#93939e')[index % 2])
                bar.setColor(color)
                bar.setBorderColor(color)
                bar.setLabelColor(QColor('#111111' if dark or index % 2 else '#ffffff'))

    @guarded
    def refresh(self):
        if self.actor.role == "ADMIN":
            selected = self.employee.currentData()
            self.employee.blockSignals(True)
            self.employee.clear()
            self.employee.addItem("Wszyscy pracownicy", None)
            employees = list_employees(self.actor)
            for row in employees:
                e = row["employee"]
                self.employee.addItem(f"{e.first_name} {e.last_name}" + (" (nieaktywny)" if not row["user"].is_active else ""), e.id)
            select_data(self.employee, selected)
            self.employee.blockSignals(False)
            for box, key, title in [(self.position_filter, 'position', 'Wszystkie stanowiska'),
                                    (self.department_filter, 'department', 'Wszystkie działy')]:
                selected = box.currentData()
                box.blockSignals(True)
                box.clear()
                box.addItem(title, None)
                for value in sorted({r[key] for r in employees}):
                    box.addItem(value, value)
                select_data(box, selected)
                box.blockSignals(False)
        report = monthly_report(self.actor, self.year.value(), self.month.value(), self.employee.currentData(),
            self.position_filter.currentData(), self.department_filter.currentData())
        self.rows = report["employees"]
        self.fill([[r["name"], r["position"], r["department"], r["age"], format_duration(r["planned"]),
            format_duration(r["actual"]), format_duration(r["balance"]), r["completed"], format_duration(r["task_seconds"])] for r in self.rows])
        for key, card in self.cards.items():
            card.set_value(format_duration(report[key]) if key in {"actual", "balance"} else report[key])
        note = f"Bilans miesiąca = praca − cały plan miesiąca. Bilans do teraz: {format_duration(report['elapsed_balance'])}. Nieobecności zmniejszają plan."
        if self.actor.role != "ADMIN" and report["next_shift"]:
            shift = report["next_shift"]
            note += f"\nBieżąca / następna zmiana: {format_datetime(shift.starts_at)} – {format_datetime(shift.ends_at)}."
        self.note.setText(note)
        chart = QChart()
        chart.layout().setContentsMargins(0, 0, 0, 0)
        chart.setBackgroundRoundness(12)
        series = QBarSeries()
        kind = self.chart_kind.currentData()
        if kind == "hours":
            labels = [str(d["day"]) for d in report["days"]]
            for key, title in [("planned", "Plan"), ("actual", "Praca")]:
                bar = QBarSet(title)
                bar.append([d[key] / 3600 for d in report["days"]])
                series.append(bar)
            chart.setTitle("Godziny pracy w poszczególnych dniach")
        else:
            if kind in {"tasks", "employee_hours", "balance"}:
                key = {"tasks": "completed", "employee_hours": "actual", "balance": "balance"}[kind]
                counts = {r["name"] + f" (#{r['id']})": r[key] / (1 if kind == "tasks" else 3600) for r in self.rows}
            else:
                key = {"positions": "position", "departments": "department", "ages": "age"}[kind]
                counts = Counter(str(r[key]) for r in self.rows if r["active"])
            labels = list(counts) or ["Brak danych"]
            bar = QBarSet("Zadania" if kind == "tasks" else "Godziny" if kind in {"employee_hours", "balance"} else "Osoby")
            bar.append(list(counts.values()) or [0])
            series.append(bar)
            chart.setTitle(self.chart_kind.currentText())
        chart.addSeries(series)
        axis = QBarCategoryAxis()
        axis.append(labels)
        chart.addAxis(axis, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(axis)
        values = QValueAxis()
        maximum = max((bar.at(i) for bar in series.barSets() for i in range(bar.count())), default=0)
        minimum = min((bar.at(i) for bar in series.barSets() for i in range(bar.count())), default=0)
        values.setRange(min(0, minimum * 1.15), max(1, maximum * 1.15))
        chart.addAxis(values, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(values)
        self.chart_view.tooltip.hide()
        self.chart_view.bar_regions = []
        old_chart = self.chart_view.chart()
        self.chart_view.setChart(chart)
        self.apply_chart_theme()
        self.add_bar_labels(chart, series, labels, values, kind)
        old_chart.deleteLater()

    def add_bar_labels(self, chart, series, categories, axis, kind):
        font = QFont('Segoe UI', 11)
        font.setBold(True)
        items = []
        sets = series.barSets()
        for set_index, bar in enumerate(sets):
            for index in range(bar.count()):
                value = bar.at(index)
                text = f'{value:.2f}'.rstrip('0').rstrip('.') if kind in {'hours', 'employee_hours', 'balance'} else str(int(value))
                label = QGraphicsSimpleTextItem(text, chart)
                label.setFont(font)
                label.setBrush(bar.labelColor())
                items.append((set_index, index, value, label))

        def place_labels():
            if chart != self.chart_view.chart():
                return
            area = chart.plotArea()
            span = axis.max() - axis.min()
            if not categories or span <= 0:
                return
            self.chart_view.bar_regions = []
            category_width = area.width() / len(categories)
            bar_width = category_width * series.barWidth() / len(sets)
            for set_index, index, value, label in items:
                x = area.left() + category_width * (index + .5) + (set_index + .5 - len(sets)/2) * bar_width
                zero_y = area.bottom() - (0 - axis.min()) / span * area.height()
                value_y = area.bottom() - (value - axis.min()) / span * area.height()
                rect = QRectF(x-bar_width/2, min(zero_y, value_y), bar_width, abs(zero_y-value_y))
                current = sets[set_index]
                formatted = format_duration(value * 3600) if kind in {'hours', 'employee_hours', 'balance'} else str(int(value))
                tooltip = f'<b>{escape(categories[index])}</b><br>{escape(current.label())}: {formatted}'
                self.chart_view.bar_regions.append((rect, tooltip))
                bounds = label.boundingRect()
                height = abs(value) / span * area.height()
                fits = value != 0 and bounds.width() + 10 <= bar_width and bounds.height() + 8 <= height
                label.setVisible(fits)
                if fits:
                    x = area.left() + category_width * (index + .5) + (set_index + .5 - len(sets)/2) * bar_width
                    y = area.bottom() - (value/2 - axis.min()) / span * area.height()
                    label.setPos(x - bounds.width()/2, y - bounds.height()/2)

            self.chart_view.update_tooltip()

        chart.plotAreaChanged.connect(lambda _area: place_labels())
        place_labels()
