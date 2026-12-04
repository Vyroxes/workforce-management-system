from PySide6.QtWidgets import QInputDialog

from app.logic.employees import delete_catalog, list_catalog, save_catalog
from app.ui.common import TablePage, confirm, guarded


class CatalogPage(TablePage):
    def __init__(self, window, kind):
        super().__init__(window, "Stanowiska" if kind == "positions" else "Działy", ["ID", "Nazwa", "Aktywne"])
        self.kind = kind
        self.button("Dodaj", self.add)
        self.button("Edytuj / przywróć", self.edit)
        self.button("Usuń (archiwizuj)", self.delete)

    @guarded
    def refresh(self):
        self.rows = list_catalog(self.actor, self.kind, True)
        self.fill([[r.id, r.name, "Tak" if r.is_active else "Nie"] for r in self.rows])

    @guarded
    def add(self):
        name, ok = QInputDialog.getText(self, "Nowy wpis", "Nazwa:")
        if ok:
            save_catalog(self.actor, self.kind, name)
            self.refresh()

    @guarded
    def edit(self):
        row = self.selected()
        name, ok = QInputDialog.getText(self, "Edycja / przywrócenie", "Nazwa:", text=row.name)
        if ok:
            save_catalog(self.actor, self.kind, name, row.id)
            self.refresh()

    @guarded
    def delete(self):
        row = self.selected()
        if confirm(self, f"Zarchiwizować „{row.name}”? Historyczne powiązania pozostaną zachowane."):
            delete_catalog(self.actor, self.kind, row.id)
            self.refresh()
