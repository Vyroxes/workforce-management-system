from app.logic.reports import list_audit
from app.ui.common import TablePage, guarded
from app.utils.datetime_utils import format_datetime


class AuditPage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Dziennik audytu — ostatnie 500 operacji", ["ID", "Data", "ID konta", "Operacja", "Szczegóły"])

    @guarded
    def refresh(self):
        self.rows = list_audit(self.actor)
        self.fill([[r.id, format_datetime(r.created_at), r.user_id, r.action, r.details] for r in self.rows])
