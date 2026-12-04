import pytest
from sqlalchemy import select

from app.database.database import get_session
from app.database.seed import seed_admin
from app.logic.auth import authenticate_user, change_password, check_session, reset_password
from app.logic.employees import deactivate_employee, list_employees, save_catalog
from app.models import User
from app.security.passwords import hash_password, verify_password


def test_bootstrap_is_idempotent_and_does_not_reset_password(system):
    seed_admin()
    with get_session() as session:
        admin = session.get(User, 1)
        assert admin.login == "admin"
        assert not admin.must_change_password
        assert not verify_password(admin.password_hash, "admin")


def test_hash_salted_and_not_plaintext():
    first, second = hash_password("a long password"), hash_password("a long password")
    assert first != second
    assert "a long password" not in first
    assert verify_password(first, "a long password")
    assert not verify_password(first, "wrong")


def test_reset_revokes_session_and_requires_change(system):
    old = system["actors"][0]
    reset_password(system["admin"], system["employees"][0], "Another temporary password")
    with pytest.raises(ValueError):
        check_session(old)
    temporary = authenticate_user("test0", "Another temporary password")
    assert temporary.must_change_password
    with pytest.raises(ValueError):
        check_session(temporary)
    with pytest.raises(ValueError):
        change_password(temporary, "Another temporary password", "Another temporary password")
    assert not change_password(temporary, "Another temporary password", "My own new password").must_change_password


def test_employee_cannot_administer_or_read_employee_list(system):
    actor = system["actors"][0]
    with pytest.raises(ValueError):
        list_employees(actor)
    with pytest.raises(ValueError):
        save_catalog(actor, "positions", "Manager")
    with pytest.raises(ValueError):
        reset_password(actor, system["employees"][1], "Another temporary password")


def test_deactivation_disables_login_and_session(system):
    deactivate_employee(system["admin"], system["employees"][0])
    with pytest.raises(ValueError):
        authenticate_user("test0", "Employee secure phrase 123")
    with pytest.raises(ValueError):
        check_session(system["actors"][0])
    assert len(list_employees(system["admin"])) == 3


def test_failed_logins_are_rate_limited(system):
    for _ in range(5):
        with pytest.raises(ValueError):
            authenticate_user("test0", "wrong")
    with pytest.raises(ValueError, match="Zbyt wiele"):
        authenticate_user("test0", "Employee secure phrase 123")
