from datetime import date, timedelta
import pytest

from app.logic.absences import save_absence
from app.logic.work_time import correct_work_time, finish_work, get_active_work, list_work_time, start_work
from app.utils.datetime_utils import utcnow


def test_work_start_stop_and_duplicate_protection(system):
    actor = system["actors"][0]
    with pytest.raises(ValueError):
        finish_work(actor)
    start_work(actor)
    assert get_active_work(actor)
    with pytest.raises(ValueError):
        start_work(actor)
    finish_work(actor)
    assert get_active_work(actor) is None
    today = date.today()
    assert len(list_work_time(actor, today.year, today.month)) == 1
    assert not list_work_time(system["actors"][1], today.year, today.month)


def test_absent_employee_cannot_start(system):
    save_absence(system["admin"], dict(employee_id=system["employees"][0], type="VACATION",
        date_from=date.today(), date_to=date.today(), note=""))
    with pytest.raises(ValueError, match="nieobecności"):
        start_work(system["actors"][0])


def test_admin_can_close_forgotten_session_and_records_correction(system):
    actor = system["actors"][0]
    start_work(actor)
    entry = get_active_work(actor)
    now = utcnow()
    with pytest.raises(ValueError):
        correct_work_time(actor, entry.id, now - timedelta(hours=1), now, "Korekta")
    correct_work_time(system["admin"], entry.id, now - timedelta(hours=1), now, "Zapomniane zakończenie")
    assert get_active_work(actor) is None
    today = date.today()
    result = list_work_time(actor, today.year, today.month)[0]["entry"]
    assert result.modified_by == 1
    assert result.correction_note == "Zapomniane zakończenie"
