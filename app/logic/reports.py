import calendar
from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import current_employee, require_user
from app.models import Absence, AuditLog, Department, Employee, Position, ScheduleEntry, Task, TaskTimeEntry, User, WorkTimeEntry
from app.utils.datetime_utils import month_bounds, overlap_seconds, to_local, to_utc, utcnow


def monthly_report(actor, year, month, employee_id=None, position=None, department=None):
    lower, upper = month_bounds(year, month)
    now = utcnow()
    with get_session() as session:
        user = require_user(session, actor)
        if user.role != "ADMIN":
            own_id = current_employee(session, actor).id
            if employee_id is not None and employee_id != own_id:
                raise ValueError("Brak dostępu do danych innego pracownika.")
            employee_id = own_id
        employees = list(session.scalars(select(Employee).order_by(Employee.last_name)))
        if employee_id is not None:
            employees = [e for e in employees if e.id == employee_id]
        if position is not None:
            position_ids = list(session.scalars(select(Position.id).where(Position.name == position)))
            employees = [e for e in employees if e.position_id in position_ids]
        if department is not None:
            department_ids = list(session.scalars(select(Department.id).where(Department.name == department)))
            employees = [e for e in employees if e.department_id in department_ids]
        ids = [e.id for e in employees]
        users = {u.id: u for u in session.scalars(select(User))}
        positions = {p.id: p.name for p in session.scalars(select(Position))}
        departments = {d.id: d.name for d in session.scalars(select(Department))}
        work = list(session.scalars(select(WorkTimeEntry).where(WorkTimeEntry.employee_id.in_(ids),
            WorkTimeEntry.started_at < upper, WorkTimeEntry.finished_at.is_(None) | (WorkTimeEntry.finished_at > lower))))
        schedules = list(session.scalars(select(ScheduleEntry).where(ScheduleEntry.employee_id.in_(ids),
            ScheduleEntry.deleted_at.is_(None), ScheduleEntry.starts_at < upper, ScheduleEntry.ends_at > lower)))
        absences = list(session.scalars(select(Absence).where(Absence.employee_id.in_(ids), Absence.deleted_at.is_(None))))
        task_entries = list(session.scalars(select(TaskTimeEntry).where(TaskTimeEntry.employee_id.in_(ids),
            TaskTimeEntry.started_at < upper, TaskTimeEntry.finished_at.is_(None) | (TaskTimeEntry.finished_at > lower))))
        completed = list(session.scalars(select(Task).where(Task.assigned_employee_id.in_(ids),
            Task.status == "COMPLETED", Task.completed_at >= lower, Task.completed_at < upper)))
        day_bounds = []
        for day in range(1, calendar.monthrange(year, month)[1] + 1):
            day_date = date(year, month, day)
            start = to_utc(datetime.combine(day_date, time.min))
            end = to_utc(datetime.combine(day_date + timedelta(days=1), time.min))
            day_bounds.append((day, start, end))
        absent_days = {(a.employee_id, day) for a in absences for day, _, _ in day_bounds
                       if a.date_from <= date(year, month, day) <= a.date_to}
        planned_by_employee = {i: 0 for i in ids}
        elapsed_by_employee = {i: 0 for i in ids}
        rows = []
        days = []
        for day, start, end in day_bounds:
            actual = sum(overlap_seconds(e.started_at, e.finished_at or now, start, end) for e in work)
            planned = 0
            for entry in schedules:
                if (entry.employee_id, day) not in absent_days:
                    seconds = overlap_seconds(entry.starts_at, entry.ends_at, start, end)
                    planned += seconds
                    planned_by_employee[entry.employee_id] += seconds
                    elapsed_by_employee[entry.employee_id] += overlap_seconds(entry.starts_at, entry.ends_at, start, min(end, now))
            days.append({"day": day, "actual": actual, "planned": planned})
        for employee in employees:
            own_work = [e for e in work if e.employee_id == employee.id]
            actual = sum(overlap_seconds(e.started_at, e.finished_at or now, lower, upper) for e in own_work)
            planned = planned_by_employee[employee.id]
            elapsed_plan = elapsed_by_employee[employee.id]
            today = date.today()
            age = today.year - employee.birth_date.year - ((today.month, today.day) < (employee.birth_date.month, employee.birth_date.day))
            rows.append({"id": employee.id, "name": f"{employee.first_name} {employee.last_name}",
                "active": users[employee.user_id].is_active, "age": age,
                "position": positions[employee.position_id], "department": departments[employee.department_id],
                "actual": actual, "planned": planned, "balance": actual - planned,
                "elapsed_balance": actual - elapsed_plan,
                "completed": sum(t.assigned_employee_id == employee.id for t in completed),
                "task_seconds": sum(overlap_seconds(e.started_at, e.finished_at or now, lower, upper)
                                    for e in task_entries if e.employee_id == employee.id)})
        upcoming = session.scalars(select(ScheduleEntry).where(ScheduleEntry.employee_id.in_(ids),
            ScheduleEntry.deleted_at.is_(None), ScheduleEntry.ends_at > now).order_by(ScheduleEntry.starts_at))
        next_shift = None
        for shift in upcoming:
            first = to_local(shift.starts_at).date()
            last = to_local(shift.ends_at - timedelta(microseconds=1)).date()
            if not any(a.employee_id == shift.employee_id and a.date_from <= last and a.date_to >= first for a in absences):
                next_shift = shift
                break
        return {"employees": rows, "days": days, "next_shift": next_shift,
                "active_count": sum(r["active"] for r in rows),
                "working_count": sum(e.finished_at is None for e in work),
                "completed_count": len(completed), "actual": sum(r["actual"] for r in rows),
                "planned": sum(r["planned"] for r in rows),
                "balance": sum(r["balance"] for r in rows),
                "elapsed_balance": sum(r["elapsed_balance"] for r in rows)}

def list_audit(actor):
    with get_session() as session:
        require_user(session, actor, admin=True)
        return list(session.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(500)))
