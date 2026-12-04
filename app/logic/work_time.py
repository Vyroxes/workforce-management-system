from datetime import timedelta
from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import audit, current_employee, require_user
from app.logic.schedules import has_absence
from app.models import Employee, TaskTimeEntry, WorkTimeEntry
from app.utils.datetime_utils import month_bounds, to_local, utcnow
from app.utils.validators import required_text


def get_active_work(actor):
    with get_session() as session:
        employee = current_employee(session, actor)
        return session.scalar(select(WorkTimeEntry).where(
            WorkTimeEntry.employee_id == employee.id, WorkTimeEntry.finished_at.is_(None)))

def start_work(actor):
    with get_session(write=True) as session:
        employee = current_employee(session, actor)
        now = utcnow()
        if to_local(now).date() < employee.hire_date:
            raise ValueError("Nie możesz rozpocząć pracy przed datą zatrudnienia.")
        if has_absence(session, employee.id, now, now + timedelta(seconds=1)):
            raise ValueError("Nie możesz rozpocząć pracy podczas nieobecności.")
        if session.scalar(select(WorkTimeEntry.id).where(
                WorkTimeEntry.employee_id == employee.id, WorkTimeEntry.finished_at.is_(None))):
            raise ValueError("Praca jest już rozpoczęta.")
        session.add(WorkTimeEntry(employee_id=employee.id, started_at=now))
        audit(session, actor.user_id, "WORK_STARTED", f"employee={employee.id}")

def finish_work(actor):
    with get_session(write=True) as session:
        employee = current_employee(session, actor)
        entry = session.scalar(select(WorkTimeEntry).where(
            WorkTimeEntry.employee_id == employee.id, WorkTimeEntry.finished_at.is_(None)))
        if not entry:
            raise ValueError("Nie rozpoczęto pracy.")
        if session.scalar(select(TaskTimeEntry.id).where(
                TaskTimeEntry.employee_id == employee.id, TaskTimeEntry.finished_at.is_(None))):
            raise ValueError("Najpierw zakończ bieżące zadanie.")
        entry.finished_at = utcnow()
        audit(session, actor.user_id, "WORK_FINISHED", f"entry={entry.id}")

def list_work_time(actor, year, month):
    lower, upper = month_bounds(year, month)
    with get_session() as session:
        user = require_user(session, actor)
        query = select(WorkTimeEntry, Employee).join(Employee).where(
            WorkTimeEntry.started_at < upper,
            (WorkTimeEntry.finished_at.is_(None)) | (WorkTimeEntry.finished_at > lower))
        if user.role != "ADMIN":
            query = query.where(WorkTimeEntry.employee_id == current_employee(session, actor).id)
        return [{"entry": entry, "employee": f"{e.first_name} {e.last_name}"}
                for entry, e in session.execute(query.order_by(WorkTimeEntry.started_at.desc()))]

def correct_work_time(actor, entry_id, start, end, note):
    note = required_text(note, "Powód korekty", 500)
    if end <= start or end > utcnow() or start > utcnow():
        raise ValueError("Sprawdź kolejność dat. Ewidencja nie może wskazywać przyszłości.")
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        entry = session.get(WorkTimeEntry, entry_id)
        if not entry:
            raise ValueError("Nie znaleziono wpisu.")
        if not entry.finished_at:
            if session.scalar(select(TaskTimeEntry.id).where(
                    TaskTimeEntry.employee_id == entry.employee_id, TaskTimeEntry.finished_at.is_(None))):
                raise ValueError("Najpierw zakończ lub anuluj aktywne zadanie pracownika.")
        if session.scalar(select(WorkTimeEntry.id).where(
                WorkTimeEntry.id != entry_id, WorkTimeEntry.employee_id == entry.employee_id,
                WorkTimeEntry.started_at < end,
                WorkTimeEntry.finished_at.is_(None) | (WorkTimeEntry.finished_at > start))):
            raise ValueError("Korekta powoduje nakładanie się sesji pracy.")
        tasks = session.scalars(select(TaskTimeEntry).where(
            TaskTimeEntry.employee_id == entry.employee_id,
            TaskTimeEntry.started_at >= entry.started_at,
            TaskTimeEntry.started_at < (entry.finished_at or utcnow())))
        for task_entry in tasks:
            if task_entry.started_at < start or (task_entry.finished_at or utcnow()) > end:
                raise ValueError("Korekta wykluczyłaby czas wykonywania zadania z sesji pracy.")
        before = f"{entry.started_at}–{entry.finished_at}"
        entry.started_at, entry.finished_at = start, end
        entry.modified_by, entry.correction_note = actor.user_id, note
        audit(session, actor.user_id, "WORK_CORRECTED", f"entry={entry_id}, before={before}, after={start}–{end}, reason={note}")