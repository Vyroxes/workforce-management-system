import pytest

from app.logic.auth import reset_password
from app.security import remember_me


@pytest.fixture
def saved_session(system, tmp_path, monkeypatch):
    monkeypatch.setattr(remember_me, 'token_path', lambda: tmp_path / 'session.bin')
    # Test the session lifecycle independently of the Windows user's DPAPI profile.
    monkeypatch.setattr(remember_me, 'protect', lambda data, decrypt=False: data)
    return system


def test_remember_restore_and_logout(saved_session):
    actor = saved_session['actors'][0]
    remember_me.remember_session(actor)
    assert remember_me.restore_session() == actor
    remember_me.forget_session()
    assert remember_me.restore_session() is None


def test_reset_revokes_remembered_session(saved_session):
    remember_me.remember_session(saved_session['actors'][0])
    reset_password(saved_session['admin'], saved_session['employees'][0], 'Another temporary password')
    assert remember_me.restore_session() is None


def test_invalid_token_does_not_log_in(saved_session):
    remember_me.token_path().write_bytes(b'invalid-token')
    assert remember_me.restore_session() is None
