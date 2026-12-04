from sqlalchemy import func, select

from app.database import database
from app.database.demo import DEMO_PASSWORD, seed_demo
from app.database.database import get_session
from app.logic.auth import authenticate_user
from app.logic.reports import monthly_report
from app.logic.tasks import finish_task, list_tasks, start_task
from app.logic.work_time import finish_work, start_work
from app.models import Employee, Task, User
from datetime import date
import pytest


def test_demo_is_repeatable_and_usable(tmp_path):
    database.configure_database(tmp_path / 'demo' / 'workforce.db')
    try:
        assert seed_demo()
        assert not seed_demo()
        admin = authenticate_user('admin', DEMO_PASSWORD)
        employee = authenticate_user('pracownik01', DEMO_PASSWORD)
        with get_session() as session:
            assert session.scalar(select(func.count(Employee.id))) == 12
            assert session.get(User, 1).role == 'ADMIN'
            assert session.scalar(select(func.count(Task.id)).where(Task.status == 'COMPLETED')) > 0
        today = date.today()
        assert monthly_report(admin, today.year, today.month)['employees']
        start_work(employee)
        task = next(r['task'] for r in list_tasks(employee) if r['task'].status == 'TODO')
        start_task(employee, task.id)
        finish_task(employee, task.id)
        finish_work(employee)
        assert authenticate_user('pracownik11', DEMO_PASSWORD).must_change_password
        with pytest.raises(ValueError):
            authenticate_user('pracownik12', DEMO_PASSWORD)
        assert seed_demo(reset=True)
    finally:
        database.engine.dispose()


def test_demo_refuses_working_database(tmp_path):
    database.configure_database(tmp_path / 'workforce.db')
    try:
        with pytest.raises(ValueError, match='demo/workforce.db'):
            seed_demo(reset=True)
    finally:
        database.engine.dispose()
