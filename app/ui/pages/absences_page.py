from app.logic.absences import delete_absence, list_absences
from app.ui.common import TablePage, confirm, guarded
from app.ui.dialogs.absence_dialog import AbsenceDialog


ABSENCE_LABELS = {"VACATION": "Urlop", "SICK_LEAVE": "Zwolnienie", "OTHER": "Inna"}


class AbsencesPage(TablePage):
    def __init__(self, window):
        super().__init__(window, "Nieobecności", ["ID", "Pracownik", "Typ", "Od", "Do", "Notatka"])
        if self.actor.role == "ADMIN":
            self.button("Dodaj", self.add)
            self.button("Edytuj", self.edit)
            self.button("Usuń", self.delete)

    @guarded
    def refresh(self):
        self.rows = list_absences(self.actor)
        self.fill([[r["absence"].id, r["employee"], ABSENCE_LABELS[r["absence"].type],
            r["absence"].date_from, r["absence"].date_to, r["absence"].note] for r in self.rows])

    @guarded
    def add(self):
        if AbsenceDialog(self.actor, parent=self).exec():
            self.refresh()

    @guarded
    def edit(self):
        if AbsenceDialog(self.actor, self.selected()["absence"], self).exec():
            self.refresh()

    @guarded
    def delete(self):
        row = self.selected()
        if confirm(self, "Usunąć nieobecność? Zmiany w grafiku ponownie wliczą się do planu godzin."):
            delete_absence(self.actor, row["absence"].id)
            self.refresh()
