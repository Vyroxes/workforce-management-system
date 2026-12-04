from datetime import date, datetime, time, timedelta
import pytest

from app.logic.absences import save_absence
from app.logic.reports import monthly_report
from app.logic.schedules import create_month_schedule, delete_month_schedule, delete_schedule, list_schedules, save_schedule
from app.utils.datetime_utils import to_utc


def test_schedule_conflicts_and_ownership(system):
    admin, employee = system["admin"], system["employees"][0]
    start = to_utc(datetime(2026, 10, 12, 8))
    end = start + timedelta(hours=8)
    save_schedule(admin, employee, start, end)
    with pytest.raises(ValueError):
        save_schedule(admin, employee, start + timedelta(hours=1), end)
    assert len(list_schedules(system["actors"][0], 2026, 10)) == 1
    assert not list_schedules(system["actors"][1], 2026, 10)
    with pytest.raises(ValueError):
        save_schedule(system["actors"][0], employee, end, end + timedelta(hours=2))
    entry = list_schedules(admin, 2026, 10)[0]["entry"]
    delete_schedule(admin, entry.id)
    assert not list_schedules(admin, 2026, 10)


def test_bulk_schedules_skip_absences_and_are_idempotent(system):
    admin = system["admin"]
    save_absence(admin, dict(employee_id=system["employees"][0], type="SICK_LEAVE",
        date_from=date(2026, 10, 1), date_to=date(2026, 10, 31), note=""))
    created, skipped = create_month_schedule(admin, system["positions"]["Magazynier"], 2026, 10, range(5), time(8), time(15))
    assert created == 22 and skipped == 22
    assert create_month_schedule(admin, system["positions"]["Magazynier"], 2026, 10, range(5), time(8), time(15)) == (0, 44)


def test_absence_reduces_existing_plan_without_deleting_history(system):
    admin, employee = system["admin"], system["employees"][0]
    start = to_utc(datetime(2026, 10, 12, 8))
    save_schedule(admin, employee, start, start + timedelta(hours=8))
    assert monthly_report(admin, 2026, 10, employee)["planned"] == 8 * 3600
    save_absence(admin, dict(employee_id=employee, type="VACATION",
        date_from=date(2026, 10, 12), date_to=date(2026, 10, 12), note=""))
    assert monthly_report(admin, 2026, 10, employee)["planned"] == 0
    assert len(list_schedules(admin, 2026, 10)) == 1


def test_report_does_not_expose_other_employee(system):
    with pytest.raises(ValueError):
        monthly_report(system["actors"][0], 2026, 10, system["employees"][1])


def test_night_shift_is_split_between_months(system):
    start = to_utc(datetime(2026, 10, 31, 22))
    end = to_utc(datetime(2026, 11, 1, 6))
    save_schedule(system["admin"], system["employees"][0], start, end)
    assert monthly_report(system["actors"][0], 2026, 10)["planned"] == 2 * 3600
    assert monthly_report(system["actors"][0], 2026, 11)["planned"] == 6 * 3600


def test_replace_and_delete_month_keep_archived_rows(system):
    from sqlalchemy import select
    from app.database.database import get_session
    from app.models import ScheduleEntry

    admin, position = system["admin"], system["positions"]["Magazynier"]
    create_month_schedule(admin, position, 2026, 10, range(5), time(8), time(15))
    create_month_schedule(admin, position, 2026, 10, range(5), time(9), time(17), replace=True)
    assert len(list_schedules(admin, 2026, 10)) == 44
    assert monthly_report(system["actors"][0], 2026, 10)["planned"] == 22 * 8 * 3600
    assert delete_month_schedule(admin, position, 2026, 10) == 44
    assert not list_schedules(admin, 2026, 10)
    with get_session() as session:
        assert len(list(session.scalars(select(ScheduleEntry)))) == 88


def test_bulk_creation_rolls_back_all_rows_on_conflict(system):
    start = to_utc(datetime(2026, 10, 15, 10))
    save_schedule(system["admin"], system["employees"][1], start, start + timedelta(hours=3))
    with pytest.raises(ValueError):
        create_month_schedule(system["admin"], system["positions"]["Magazynier"], 2026, 10, range(5), time(8), time(16))
    assert len(list_schedules(system["admin"], 2026, 10)) == 1
