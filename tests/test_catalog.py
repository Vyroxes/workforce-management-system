from datetime import date

import pytest

from app.logic.employees import delete_catalog, get_profile, list_catalog, save_catalog, save_employee
from app.logic.schedules import delete_month_schedule


@pytest.mark.parametrize("kind", ["positions", "departments"])
def test_adding_archived_name_restores_original_record(system, kind):
    admin = system["admin"]
    save_catalog(admin, kind, "Obsługa")
    original = next(item for item in list_catalog(admin, kind) if item.name == "Obsługa")
    delete_catalog(admin, kind, original.id)
    assert original.id not in [item.id for item in list_catalog(admin, kind)]
    save_catalog(admin, kind, "  OBSŁUGA  ")
    matches = [item for item in list_catalog(admin, kind, True) if item.name.casefold() == "obsługa"]
    assert len(matches) == 1
    assert matches[0].id == original.id
    assert matches[0].is_active
    with pytest.raises(ValueError):
        save_catalog(admin, kind, "obsługa")


def test_archived_position_cannot_be_assigned_or_used_for_bulk_delete(system):
    admin = system["admin"]
    save_catalog(admin, "positions", "Archiwalne")
    position = next(p for p in list_catalog(admin, "positions") if p.name == "Archiwalne")
    delete_catalog(admin, "positions", position.id)
    with pytest.raises(ValueError, match="aktywne stanowisko"):
        delete_month_schedule(admin, position.id, 2026, 10)
    with pytest.raises(ValueError, match="aktywne stanowisko"):
        save_employee(admin, dict(first_name="Jan", last_name="Test", email="jan@example.com",
            phone="123456789", login="nowy", password="Temporary password", birth_date=date(1990, 1, 1),
            hire_date=date(2020, 1, 1), position_id=position.id,
            department_id=system["department"], is_active=False))


def test_profile_is_scoped_to_authenticated_employee(system):
    first = get_profile(system["actors"][0])
    second = get_profile(system["actors"][1])
    assert first["Imię"] == "Test0"
    assert second["Imię"] == "Test1"
    assert first["Data urodzenia"] == "1990-01-01"
    assert "password_hash" not in first
