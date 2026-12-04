from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import audit, current_employee, require_user
from app.models import Employee, Position, Task, TaskTimeEntry, WorkTimeEntry
from app.utils.datetime_utils import utcnow
from app.utils.validators import required_text


def list_tasks(actor):
    with get_session() as session:
        user = require_user(session, actor)
        query = select(Task, Position.name, Employee.first_name, Employee.last_name).join(
            Position, Task.position_id == Position.id).outerjoin(Employee, Task.assigned_employee_id == Employee.id)
        if user.role != "ADMIN":
            employee = current_employee(session, actor)
            query = query.where(
                ((Task.position_id == employee.position_id) & Task.status.in_(["TODO", "IN_PROGRESS"]))
                | ((Task.assigned_employee_id == employee.id) & (Task.status == "COMPLETED"))
            )
        rows = session.execute(query.order_by(Task.deadline, Task.id)).all()
        seconds_by_task = {}
        now = utcnow()
        if rows:
            entries = session.execute(
                select(TaskTimeEntry.task_id, TaskTimeEntry.started_at, TaskTimeEntry.finished_at)
                .where(TaskTimeEntry.task_id.in_(query.with_only_columns(Task.id).order_by(None))))
            for task_id, started_at, finished_at in entries:
                seconds_by_task[task_id] = seconds_by_task.get(task_id, 0) + ((finished_at or now) - started_at).total_seconds()
        result = []
        for task, position, first, last in rows:
            seconds = seconds_by_task.get(task.id, 0)
            result.append({"task": task, "position": position, "employee": f"{first} {last}" if first else "—", "seconds": seconds})
        return result

def save_task(actor, values, task_id=None):
    title = required_text(values["title"], "Nazwa zadania", 160)
    if values["priority"] not in {"LOW", "MEDIUM", "HIGH"}:
        raise ValueError("Nieprawidłowy priorytet.")
    if not 1 <= values["estimated_minutes"] <= 100000:
        raise ValueError("Szacowany czas musi wynosić od 1 do 100000 minut.")
    if len(values["description"]) > 10000:
        raise ValueError("Opis jest za długi (maks. 10000 znaków).")
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        position = session.get(Position, values["position_id"]) if values["position_id"] else None
        if not position or not position.is_active:
            raise ValueError("Wybierz aktywne stanowisko.")
        task = session.get(Task, task_id) if task_id else Task(status="TODO", created_at=utcnow())
        if not task or task.status in {"COMPLETED", "CANCELLED"}:
            raise ValueError("Zakończonego lub anulowanego zadania nie można edytować.")
        if task.status == "IN_PROGRESS" and task.position_id != position.id:
            raise ValueError("Nie można przenieść trwającego zadania na inne stanowisko.")
        task.title = title
        task.description = values["description"].strip()
        task.estimated_minutes = values["estimated_minutes"]
        task.deadline = values["deadline"]
        task.priority = values["priority"]
        task.position_id = position.id
        session.add(task)
        session.flush()
        audit(session, actor.user_id, "TASK_SAVED", f"task={task.id}")
        return task.id

def start_task(actor, task_id):
    with get_session(write=True) as session:
        employee = current_employee(session, actor)
        task = session.get(Task, task_id)
        if not task or task.position_id != employee.position_id or task.status != "TODO":
            raise ValueError("Zadanie jest niedostępne lub zostało już pobrane.")
        if not session.scalar(select(WorkTimeEntry.id).where(
                WorkTimeEntry.employee_id == employee.id, WorkTimeEntry.finished_at.is_(None))):
            raise ValueError("Najpierw rozpocznij pracę w zakładce Czas pracy.")
        if session.scalar(select(TaskTimeEntry.id).where(
                TaskTimeEntry.employee_id == employee.id, TaskTimeEntry.finished_at.is_(None))):
            raise ValueError("Najpierw zakończ bieżące zadanie.")
        task.status = "IN_PROGRESS"
        task.assigned_employee_id = employee.id
        session.add(TaskTimeEntry(task_id=task.id, employee_id=employee.id, started_at=utcnow()))
        audit(session, actor.user_id, "TASK_STARTED", f"task={task.id}")

def finish_task(actor, task_id):
    with get_session(write=True) as session:
        employee = current_employee(session, actor)
        task = session.get(Task, task_id)
        if not task or task.status != "IN_PROGRESS" or task.assigned_employee_id != employee.id:
            raise ValueError("Możesz zakończyć tylko swoje aktywne zadanie.")
        entry = session.scalar(select(TaskTimeEntry).where(TaskTimeEntry.task_id == task.id, TaskTimeEntry.finished_at.is_(None)))
        if not entry:
            raise ValueError("Brak aktywnego pomiaru czasu zadania.")
        entry.finished_at = utcnow()
        task.completed_at = entry.finished_at
        task.status = "COMPLETED"
        audit(session, actor.user_id, "TASK_COMPLETED", f"task={task.id}")

def cancel_task(actor, task_id):
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        task = session.get(Task, task_id)
        if not task or task.status in {"CANCELLED", "COMPLETED"}:
            raise ValueError("Zadanie jest już zakończone lub anulowane.")
        for entry in session.scalars(select(TaskTimeEntry).where(TaskTimeEntry.task_id == task.id, TaskTimeEntry.finished_at.is_(None))):
            entry.finished_at = utcnow()
        task.status = "CANCELLED"
        audit(session, actor.user_id, "TASK_CANCELLED", f"task={task.id}")
