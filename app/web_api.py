"""Local desktop bridge. The authenticated actor stays in Python."""
from datetime import date, datetime, time
from threading import RLock
import logging

from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError

from app.database.database import get_session
from app.logic import absences, auth, employees, reports, schedules, tasks, work_time
from app.security import remember_me
from app.utils.datetime_utils import to_local, to_utc

PRIVATE = {"password_hash", "password_version", "failed_attempts", "locked_until"}


def public(value):
    if isinstance(value, datetime):
        return to_local(value).isoformat(timespec="seconds")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: public(item) for key, item in value.items()}
    if isinstance(value, list):
        return [public(item) for item in value]
    model = inspect(value, raiseerr=False)
    if model is not None:
        return {field.key: public(getattr(value, field.key))
                for field in model.mapper.column_attrs if field.key not in PRIVATE}
    return value


def timestamp(value):
    return to_utc(datetime.fromisoformat(value))


def form_values(function, dates=(), timestamps=()):
    def save(actor, fields, record_id=None):
        values = dict(fields)
        for key in dates:
            values[key] = date.fromisoformat(values[key])
        for key in timestamps:
            values[key] = timestamp(values[key])
        return function(actor, values, record_id)
    return save


OPERATIONS = {
    "report": reports.monthly_report, "audit": reports.list_audit,
    "employees": employees.list_employees, "catalog": employees.list_catalog,
    "save_catalog": employees.save_catalog, "delete_catalog": employees.delete_catalog,
    "save_employee": form_values(employees.save_employee, dates=("birth_date", "hire_date")),
    "deactivate_employee": employees.deactivate_employee,
    "reset_password": auth.reset_password, "profile": employees.get_profile,
    "absences": absences.list_absences, "save_absence": form_values(absences.save_absence, dates=("date_from", "date_to")),
    "delete_absence": absences.delete_absence,
    "schedule": schedules.list_schedules,
    "save_schedule": lambda a, employee, start, end, record=None: schedules.save_schedule(a, employee, timestamp(start), timestamp(end), record),
    "bulk_schedule": lambda a, pos, y, m, days, start, end, replace: list(schedules.create_month_schedule(a, pos, y, m, days, time.fromisoformat(start), time.fromisoformat(end), replace)),
    "delete_month_schedule": schedules.delete_month_schedule,
    "delete_schedule": schedules.delete_schedule,
    "tasks": tasks.list_tasks, "save_task": form_values(tasks.save_task, timestamps=("deadline",)),
    "start_task": tasks.start_task, "finish_task": tasks.finish_task, "cancel_task": tasks.cancel_task,
    "work": work_time.list_work_time, "active_work": work_time.get_active_work,
    "start_work": work_time.start_work, "finish_work": work_time.finish_work,
    "correct_work": lambda a, record, start, end, note: work_time.correct_work_time(a, record, timestamp(start), timestamp(end), note),
}


class DesktopApi:
    def __init__(self):
        self._actor = None
        self._remember = False
        self._lock = RLock()

    def _identity(self):
        actor = self._actor
        return None if actor is None else {
            "login": actor.login, "role": actor.role, "mustChangePassword": actor.must_change_password,
        }

    def _dispatch(self, name, args):
        if name == "session":
            if self._actor is None:
                self._actor = remember_me.restore_session()
            return self._identity()
        if name == "login":
            login, password, remember = args
            actor = auth.authenticate_user(login, password)
            remember_me.forget_session()
            if remember and not actor.must_change_password:
                remember_me.remember_session(actor)
            self._actor, self._remember = actor, bool(remember)
            return self._identity()
        if name == "logout":
            remember_me.forget_session()
            self._actor, self._remember = None, False
            return None
        if self._actor is None:
            raise auth.SessionExpired("Zaloguj się ponownie.")
        if name == "password":
            self._actor = auth.change_password(self._actor, *args)
            if self._remember:
                remember_me.remember_session(self._actor)
            return self._identity()
        if self._actor.must_change_password:
            raise ValueError("Najpierw zmień hasło.")
        if name == "employee_id":
            with get_session() as session:
                return auth.current_employee(session, self._actor).id
        operation = OPERATIONS.get(name)
        if operation is None:
            raise ValueError("Nieznana operacja.")
        return public(operation(self._actor, *args))

    def request(self, name, args):
        with self._lock:
            try:
                return {"ok": True, "data": self._dispatch(name, args)}
            except auth.SessionExpired as error:
                self._actor, self._remember = None, False
                return {"ok": False, "expired": True, "error": str(error)}
            except ValueError as error:
                return {"ok": False, "error": str(error)}
            except (SQLAlchemyError, OSError, TypeError, KeyError):
                logging.getLogger("wms").exception("Desktop operation failed")
                return {"ok": False, "error": "Nie udało się wykonać operacji."}
