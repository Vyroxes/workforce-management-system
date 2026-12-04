from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select

from app.database.database import get_session
from app.models import AuditLog, Employee, User
from app.security.passwords import hash_password, verify_password
from app.utils.datetime_utils import utcnow
from app.utils.validators import validate_password


class SessionExpired(ValueError):
    pass

@dataclass(frozen=True)
class LoginSession:
    user_id: int
    password_version: int
    role: str
    login: str
    must_change_password: bool

def login_session(user):
    return LoginSession(user.id, user.password_version, user.role, user.login, user.must_change_password)

def audit(session, user_id, action, details=""):
    session.add(AuditLog(user_id=user_id, created_at=utcnow(), action=action, details=str(details)))
    session.info.setdefault("audit_events", []).append((user_id, action))

def require_user(session, actor, admin=False, allow_password_change=False):
    user = session.get(User, actor.user_id)
    if not user or not user.is_active or user.password_version != actor.password_version:
        raise SessionExpired("Sesja wygasła lub konto jest nieaktywne. Zaloguj się ponownie.")
    if user.must_change_password and not allow_password_change:
        raise SessionExpired("Najpierw zmień hasło.")
    if admin and user.role != "ADMIN":
        raise ValueError("Ta operacja wymaga uprawnień administratora.")
    return user

def current_employee(session, actor):
    user = require_user(session, actor)
    employee = session.scalar(select(Employee).where(Employee.user_id == user.id))
    if not employee:
        raise ValueError("To konto nie ma profilu pracownika.")
    return employee

def authenticate_user(login, password):
    error = "Nieprawidłowy login lub hasło albo konto jest nieaktywne."
    actor = None
    with get_session(write=True) as session:
        user = session.scalar(select(User).where(User.login == login.strip().lower()))
        now = utcnow()
        if user and user.locked_until and user.locked_until > now:
            error = "Zbyt wiele prób. Spróbuj ponownie za chwilę."
        elif user and user.is_active and verify_password(user.password_hash, password):
            user.failed_attempts = 0
            user.locked_until = None
            user.last_login = now
            audit(session, user.id, "LOGIN")
            actor = login_session(user)
        else:
            if user:
                user.failed_attempts += 1
                if user.failed_attempts >= 5:
                    user.locked_until = now + timedelta(seconds=30)
                    user.failed_attempts = 0
                audit(session, user.id, "LOGIN_FAILED")
            else:
                hash_password(password[:128])
    if actor is None:
        raise ValueError(error)
    return actor

def change_password(actor, old_password, new_password):
    validate_password(new_password)
    with get_session(write=True) as session:
        user = require_user(session, actor, allow_password_change=True)
        if not verify_password(user.password_hash, old_password):
            raise ValueError("Aktualne hasło jest niepoprawne.")
        if verify_password(user.password_hash, new_password):
            raise ValueError("Nowe hasło musi różnić się od dotychczasowego.")
        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        user.password_version += 1
        audit(session, user.id, "PASSWORD_CHANGED")
        return login_session(user)

def reset_password(actor, employee_id, password):
    validate_password(password)
    with get_session(write=True) as session:
        require_user(session, actor, admin=True)
        employee = session.get(Employee, employee_id)
        if not employee:
            raise ValueError("Nie znaleziono pracownika.")
        user = session.get(User, employee.user_id)
        user.password_hash = hash_password(password)
        user.must_change_password = True
        user.password_version += 1
        user.failed_attempts = 0
        user.locked_until = None
        audit(session, actor.user_id, "PASSWORD_RESET", f"employee={employee_id}")

def check_session(actor):
    with get_session() as session:
        return login_session(require_user(session, actor))
