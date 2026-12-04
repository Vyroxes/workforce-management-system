import calendar
from datetime import datetime, timedelta

from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import audit, current_employee, require_user
from app.models import Absence, Employee, Position, ScheduleEntry, User
from app.utils.datetime_utils import month_bounds, to_local, to_utc, utcnow


def has_absence(session, employee_id, start, end):
    first = to_local(start).date()
    last = to_local(end - timedelta(microseconds=1)).date()
    return session.scalar(select(Absence.id).where(
        Absence.employee_id == employee_id, Absence.deleted_at.is_(None),
        Absence.date_from <= last, Absence.date_to >= first)) is not None

def validate_schedule(session, employee_id, start, end, entry_id=None):
    employee = session.get(Employee, employee_id)
    if not employee or not session.get(User, employee.user_id).is_active:
        raise ValueError("Wybierz aktywnego pracownika.")
    if end <= start or end - start > timedelta(hours=24):
        raise ValueError("Zmiana musi trwać od 1 minuty do 24 godzin.")
    if to_local(start).date() < employee.hire_date:
        raise ValueError("Zmiana nie może przypadać przed zatrudnieniem.")
    if has_absence(session, employee_id, start, end):
        raise ValueError("Zmiana koliduje z nieobecnością pracownika.")
    query = select(ScheduleEntry.id).where(
        ScheduleEntry.employee_id == employee_id, ScheduleEntry.deleted_at.is_(None),
        ScheduleEntry.starts_at < end, ScheduleEntry.ends_at > start)
    if entry_id:
        query = query.where(ScheduleEntry.id != entry_id)
    if session.scalar(query):
        raise ValueError(f"Nakładające się zmiany: {employee.first_name} {employee.last_name}, {to_local(start):%Y-%m-%d}.")

def list_schedules(actor, year, month):
    lower, upper = month_bounds(year, month)
    with get_session() as session:
        user = require_user(session, actor)
        query = select(ScheduleEntry, Employee).join(Employee).where(
            ScheduleEntry.deleted_at.is_(None), ScheduleEntry.starts_at < upper, ScheduleEntry.ends_at > lower)
        if user.role != "ADMIN":
            query = query.where(ScheduleEntry.employee_id == current_employee(session, actor).id)
        return [{"entry": entry, "employee": f"{e.first_name} {e.last_name}"}
                for entry, e in session.execute(query.order_by(ScheduleEntry.starts_at, Employee.last_name))]

def save_schedule(actor, employee_id, start, end, entry_id=None):
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        validate_schedule(session, employee_id, start, end, entry_id)
        entry = session.get(ScheduleEntry, entry_id) if entry_id else ScheduleEntry()
        if not entry or entry.deleted_at:
            raise ValueError("Nie znaleziono wpisu grafiku.")
        before = f"{entry.starts_at}–{entry.ends_at}" if entry_id else "new"
        entry.employee_id, entry.starts_at, entry.ends_at = employee_id, start, end
        session.add(entry)
        session.flush()
        audit(session, actor.user_id, "SCHEDULE_SAVED", f"entry={entry.id}, before={before}, after={start}–{end}")

def create_month_schedule(actor, position_id, year, month, weekdays, start_time, end_time, replace=False):
    if not weekdays or not set(weekdays) <= set(range(7)):
        raise ValueError("Wybierz przynajmniej jeden dzień tygodnia.")
    if start_time == end_time:
        raise ValueError("Godzina rozpoczęcia i zakończenia nie mogą być takie same.")
    created = skipped = 0
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        position = session.get(Position, position_id) if position_id else None
        if not position or not position.is_active:
            raise ValueError("Wybierz aktywne stanowisko.")
        employees = list(session.scalars(select(Employee).join(User).where(
            Employee.position_id == position_id, User.is_active.is_(True))))
        if not employees:
            raise ValueError("Brak aktywnych pracowników na wybranym stanowisku.")
        if replace:
            lower, upper = month_bounds(year, month)
            for entry in session.scalars(select(ScheduleEntry).where(
                    ScheduleEntry.employee_id.in_([e.id for e in employees]),
                    ScheduleEntry.deleted_at.is_(None), ScheduleEntry.starts_at >= lower, ScheduleEntry.starts_at < upper)):
                entry.deleted_at = utcnow()
                audit(session, actor.user_id, "SCHEDULE_REPLACED", f"entry={entry.id}")
            session.flush()
        for day in range(1, calendar.monthrange(year, month)[1] + 1):
            date = datetime(year, month, day).date()
            if date.weekday() not in weekdays:
                continue
            local_start = datetime.combine(date, start_time)
            local_end = datetime.combine(date, end_time)
            if end_time < start_time:
                local_end += timedelta(days=1)
            start, end = to_utc(local_start), to_utc(local_end)
            for employee in employees:
                if date < employee.hire_date or has_absence(session, employee.id, start, end):
                    skipped += 1
                    continue
                if session.scalar(select(ScheduleEntry.id).where(
                        ScheduleEntry.employee_id == employee.id, ScheduleEntry.deleted_at.is_(None),
                        ScheduleEntry.starts_at == start, ScheduleEntry.ends_at == end)):
                    skipped += 1
                    continue
                validate_schedule(session, employee.id, start, end)
                session.add(ScheduleEntry(employee_id=employee.id, starts_at=start, ends_at=end))
                session.flush()
                created += 1
        audit(session, actor.user_id, "MONTH_SCHEDULE_CREATED", f"position={position_id}, month={year}-{month}, created={created}, skipped={skipped}")
    return created, skipped

def delete_month_schedule(actor, position_id, year, month):
    lower, upper = month_bounds(year, month)
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        position = session.get(Position, position_id) if position_id else None
        if not position or not position.is_active:
            raise ValueError("Wybierz aktywne stanowisko.")
        ids = select(Employee.id).where(Employee.position_id == position_id)
        entries = list(session.scalars(select(ScheduleEntry).where(
            ScheduleEntry.employee_id.in_(ids), ScheduleEntry.deleted_at.is_(None),
            ScheduleEntry.starts_at >= lower, ScheduleEntry.starts_at < upper)))
        for entry in entries:
            entry.deleted_at = utcnow()
            audit(session, actor.user_id, "SCHEDULE_DELETED", f"entry={entry.id}")
        return len(entries)

def delete_schedule(actor, entry_id):
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        entry = session.get(ScheduleEntry, entry_id)
        if not entry or entry.deleted_at:
            raise ValueError("Nie znaleziono wpisu grafiku.")
        entry.deleted_at = utcnow()
        audit(session, actor.user_id, "SCHEDULE_DELETED", f"entry={entry_id}")
