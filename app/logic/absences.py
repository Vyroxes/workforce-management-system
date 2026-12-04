from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import audit, current_employee, require_user
from app.models import Absence, Employee
from app.utils.datetime_utils import utcnow


def list_absences(actor):
    with get_session() as session:
        user = require_user(session, actor)
        query = select(Absence, Employee).join(Employee).where(Absence.deleted_at.is_(None))
        if user.role != "ADMIN":
            query = query.where(Absence.employee_id == current_employee(session, actor).id)
        return [{"absence": a, "employee": f"{e.first_name} {e.last_name}"}
                for a, e in session.execute(query.order_by(Absence.date_from.desc()))]

def save_absence(actor, values, absence_id=None):
    start, end = values["date_from"], values["date_to"]
    if end < start:
        raise ValueError("Data końcowa nie może poprzedzać początkowej.")
    if values["type"] not in {"VACATION", "SICK_LEAVE", "OTHER"}:
        raise ValueError("Nieprawidłowy typ nieobecności.")
    if len(values["note"]) > 500:
        raise ValueError("Notatka może mieć maksymalnie 500 znaków.")
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        if not session.get(Employee, values["employee_id"]):
            raise ValueError("Wybierz pracownika.")
        query = select(Absence.id).where(Absence.employee_id == values["employee_id"],
            Absence.deleted_at.is_(None), Absence.date_from <= end, Absence.date_to >= start)
        if absence_id:
            query = query.where(Absence.id != absence_id)
        if session.scalar(query):
            raise ValueError("Nieobecność nakłada się na istniejący wpis.")
        absence = session.get(Absence, absence_id) if absence_id else Absence()
        if not absence or absence.deleted_at:
            raise ValueError("Nie znaleziono nieobecności.")
        for key in ("employee_id", "type", "date_from", "date_to", "note"):
            setattr(absence, key, values[key])
        session.add(absence)
        session.flush()
        audit(session, actor.user_id, "ABSENCE_SAVED", f"absence={absence.id}, employee={absence.employee_id}, dates={start}–{end}")

def delete_absence(actor, absence_id):
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        absence = session.get(Absence, absence_id)
        if not absence or absence.deleted_at:
            raise ValueError("Nie znaleziono nieobecności.")
        absence.deleted_at = utcnow()
        audit(session, actor.user_id, "ABSENCE_DELETED", f"absence={absence_id}")