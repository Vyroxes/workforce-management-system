from datetime import date

from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import audit, current_employee, require_user
from app.models import Department, Employee, Position, Task, TaskTimeEntry, User, WorkTimeEntry
from app.security.passwords import hash_password
from app.utils.datetime_utils import utcnow
from app.utils.validators import required_text, validate_email, validate_login, validate_password


def list_employees(actor):
    with get_session() as session:
        require_user(session, actor, admin=True)
        rows = session.execute(select(Employee, User, Position, Department)
            .join(User, Employee.user_id == User.id)
            .join(Position, Employee.position_id == Position.id)
            .join(Department, Employee.department_id == Department.id)
            .order_by(Employee.last_name, Employee.first_name)).all()
        return [{"employee": e, "user": u, "position": p.name, "department": d.name} for e, u, p, d in rows]

def list_catalog(actor, kind, include_inactive=False):
    model = {"positions": Position, "departments": Department}[kind]
    with get_session() as session:
        require_user(session, actor, admin=True)
        query = select(model).order_by(model.name)
        if not include_inactive:
            query = query.where(model.is_active.is_(True))
        return list(session.scalars(query))

def save_catalog(actor, kind, name, record_id=None):
    model = {"positions": Position, "departments": Department}[kind]
    name = required_text(name, "Nazwa")
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        archived = None
        for other in session.scalars(select(model)):
            if other.name.casefold() == name.casefold() and other.id != record_id:
                if record_id is not None or other.is_active:
                    raise ValueError("Ta nazwa już istnieje. Wpis archiwalny możesz przywrócić przez Dodaj.")
                archived = other
        item = session.get(model, record_id) if record_id else archived or model()
        if not item:
            raise ValueError("Nie znaleziono wpisu.")
        item.name = name
        item.is_active = True
        session.add(item)
        session.flush()
        audit(session, actor.user_id, "CATALOG_RESTORED" if archived else "CATALOG_SAVED",
              f"{kind}={item.id}, name={name}")


def get_profile(actor):
    with get_session() as session:
        user = require_user(session, actor)
        profile = {"Login": user.login, "Rola": user.role,
                   "Status konta": "Aktywne" if user.is_active else "Nieaktywne"}
        if user.role == "EMPLOYEE":
            employee = current_employee(session, actor)
            profile.update({
                "Imię": employee.first_name,
                "Nazwisko": employee.last_name,
                "Data urodzenia": employee.birth_date.isoformat(),
                "E-mail": employee.email,
                "Telefon": employee.phone,
                "Data zatrudnienia": employee.hire_date.isoformat(),
                "Stanowisko": session.get(Position, employee.position_id).name,
                "Dział": session.get(Department, employee.department_id).name,
            })
        return profile

def delete_catalog(actor, kind, record_id):
    model = {"positions": Position, "departments": Department}[kind]
    field = Employee.position_id if kind == "positions" else Employee.department_id
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        item = session.get(model, record_id)
        if not item:
            raise ValueError("Nie znaleziono wpisu.")
        if session.scalar(select(Employee.id).join(User).where(field == record_id, User.is_active.is_(True))):
            raise ValueError("Najpierw przenieś lub dezaktywuj przypisanych pracowników.")
        if kind == "positions" and session.scalar(select(Task.id).where(
                Task.position_id == record_id, Task.status.in_(["TODO", "IN_PROGRESS"]))):
            raise ValueError("Najpierw anuluj lub zakończ zadania tego stanowiska.")
        item.is_active = False
        audit(session, actor.user_id, "CATALOG_ARCHIVED", f"{kind}={record_id}")

def end_employee_sessions(session, employee_id):
    now = utcnow()
    for entry in session.scalars(select(TaskTimeEntry).where(
            TaskTimeEntry.employee_id == employee_id, TaskTimeEntry.finished_at.is_(None))):
        entry.finished_at = now
        task = session.get(Task, entry.task_id)
        task.status = "TODO"
        task.assigned_employee_id = None
    for entry in session.scalars(select(WorkTimeEntry).where(
            WorkTimeEntry.employee_id == employee_id, WorkTimeEntry.finished_at.is_(None))):
        entry.finished_at = now

def save_employee(actor, values, employee_id=None):
    first = required_text(values["first_name"], "Imię", 80)
    last = required_text(values["last_name"], "Nazwisko", 80)
    email = validate_email(values["email"])
    phone = required_text(values["phone"], "Telefon", 40)
    login = validate_login(values["login"])
    birth, hire = values["birth_date"], values["hire_date"]
    if birth >= date.today() or hire <= birth:
        raise ValueError("Sprawdź datę urodzenia i zatrudnienia.")
    if not employee_id:
        validate_password(values["password"])
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        employee = session.get(Employee, employee_id) if employee_id else Employee()
        if not employee:
            raise ValueError("Nie znaleziono pracownika.")
        user = session.get(User, employee.user_id) if employee_id else User(role="EMPLOYEE")
        duplicate = session.scalar(select(User).where(User.login == login))
        if duplicate and duplicate.id != user.id:
            raise ValueError("Login jest już zajęty.")
        for model, key in [(Position, "position_id"), (Department, "department_id")]:
            item = session.get(model, values[key]) if values[key] else None
            if not item or not item.is_active:
                raise ValueError("Wybierz aktywne stanowisko i dział.")
        if employee_id and employee.position_id != values["position_id"]:
            if session.scalar(select(TaskTimeEntry.id).where(
                    TaskTimeEntry.employee_id == employee_id, TaskTimeEntry.finished_at.is_(None))):
                raise ValueError("Nie można zmienić stanowiska w trakcie wykonywania zadania.")
        if employee_id and user.is_active and not values["is_active"]:
            end_employee_sessions(session, employee_id)
        if employee_id and (user.is_active != values["is_active"] or user.login != login):
            user.password_version += 1
        user.login = login
        user.is_active = values["is_active"]
        if not employee_id:
            user.password_hash = hash_password(values["password"])
            user.must_change_password = True
        session.add(user)
        session.flush()
        employee.user_id = user.id
        employee.first_name, employee.last_name = first, last
        employee.email, employee.phone = email, phone
        employee.birth_date, employee.hire_date = birth, hire
        employee.position_id = values["position_id"]
        employee.department_id = values["department_id"]
        session.add(employee)
        session.flush()
        audit(session, actor.user_id, "EMPLOYEE_SAVED", f"employee={employee.id}, active={user.is_active}")
        return employee.id

def deactivate_employee(actor, employee_id):
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        employee = session.get(Employee, employee_id)
        if not employee:
            raise ValueError("Nie znaleziono pracownika.")
        user = session.get(User, employee.user_id)
        end_employee_sessions(session, employee_id)
        user.is_active = False
        user.password_version += 1
        audit(session, actor.user_id, "EMPLOYEE_DEACTIVATED", f"employee={employee_id}")
