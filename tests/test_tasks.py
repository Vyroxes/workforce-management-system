from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy import event

from app.database.database import get_session
from app.logic.employees import deactivate_employee
from app.logic.tasks import cancel_task, finish_task, list_tasks, save_task, start_task
from app.logic.work_time import finish_work, start_work
from app.models import Employee, TaskTimeEntry, WorkTimeEntry
from app.utils.datetime_utils import utcnow


def make_task(system):
    return save_task(system["admin"], dict(title="Przygotowanie paczek", description="Opis",
        position_id=system["positions"]["Magazynier"], estimated_minutes=60,
        deadline=utcnow() + timedelta(days=1), priority="HIGH"))


def test_task_history_uses_fixed_number_of_queries(system):
    from app.database import database
    tasks = [make_task(system) for _ in range(12)]
    actor = system['actors'][0]
    start_work(actor)
    start_task(actor, tasks[0])
    finish_task(actor, tasks[0])
    queries = []

    def count(*args):
        queries.append(1)

    event.listen(database.engine, 'before_cursor_execute', count)
    try:
        rows = list_tasks(system['admin'])
    finally:
        event.remove(database.engine, 'before_cursor_execute', count)
    assert len(rows) == 12
    assert len(queries) == 3
    assert next(r for r in rows if r['task'].id == tasks[0])['seconds'] >= 0


def test_task_requires_work_and_correct_position(system):
    task = make_task(system)
    with pytest.raises(ValueError):
        start_task(system["actors"][0], task)
    start_work(system["actors"][2])
    with pytest.raises(ValueError):
        start_task(system["actors"][2], task)
    assert list_tasks(system["actors"][2]) == []


def test_task_lifecycle_and_ownership(system):
    first, second = system["actors"][:2]
    task = make_task(system)
    start_work(first)
    start_work(second)
    start_task(first, task)
    with pytest.raises(ValueError):
        start_task(second, task)
    with pytest.raises(ValueError):
        finish_task(second, task)
    with pytest.raises(ValueError):
        finish_work(first)
    with pytest.raises(ValueError):
        start_task(first, make_task(system))
    finish_task(first, task)
    assert any(r["task"].id == task and r["task"].status == "COMPLETED" for r in list_tasks(first))
    assert all(r["task"].id != task for r in list_tasks(second))
    with get_session(write=True) as session:
        session.get(Employee, system["employees"][0]).position_id = system["positions"]["Księgowy"]
    assert any(r["task"].id == task for r in list_tasks(first))
    assert any(r["task"].id == task and r["task"].status == "COMPLETED" for r in list_tasks(system["admin"]))
    finish_work(first)


def test_simultaneous_claim_has_exactly_one_winner(system):
    task = make_task(system)
    for actor in system["actors"][:2]:
        start_work(actor)

    def claim(actor):
        try:
            start_task(actor, task)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(claim, system["actors"][:2]))
    assert sum(results) == 1
    with get_session() as session:
        assert len(list(session.scalars(select(TaskTimeEntry).where(TaskTimeEntry.task_id == task)))) == 1


def test_cancellation_preserves_time_and_unblocks_work_stop(system):
    actor = system["actors"][0]
    task = make_task(system)
    start_work(actor)
    start_task(actor, task)
    cancel_task(system["admin"], task)
    finish_work(actor)
    assert list_tasks(actor) == []
    assert list_tasks(system["admin"])[0]["task"].status == "CANCELLED"
    with get_session() as session:
        assert session.scalar(select(TaskTimeEntry)).finished_at is not None


def test_deactivation_releases_task_and_preserves_sessions(system):
    task = make_task(system)
    start_work(system["actors"][0])
    start_task(system["actors"][0], task)
    deactivate_employee(system["admin"], system["employees"][0])
    assert list_tasks(system["actors"][1])[0]["task"].status == "TODO"
    with get_session() as session:
        assert session.scalar(select(TaskTimeEntry)).finished_at
        assert session.scalar(select(WorkTimeEntry)).finished_at
