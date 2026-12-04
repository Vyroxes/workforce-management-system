import ctypes
from ctypes import wintypes
import hashlib
import secrets

from app.database.database import default_database_path, get_session
from app.logic.auth import audit, login_session, require_user
from app.models import RememberedSession, User
from app.utils.datetime_utils import utcnow


class DataBlob(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_char))]


def protect(data, decrypt=False):
    # Windows DPAPI binds the saved token to the current Windows account.
    buffer = ctypes.create_string_buffer(data)
    source = DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    target = DataBlob()
    crypt = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    if decrypt:
        ok = crypt.CryptUnprotectData(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target))
    else:
        ok = crypt.CryptProtectData(ctypes.byref(source), 'Workforce session', None, None, None, 1, ctypes.byref(target))
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        kernel.LocalFree(ctypes.cast(target.data, ctypes.c_void_p))


def token_path():
    from app.database import database
    path = database.engine.url.database if database.engine is not None else default_database_path()
    from pathlib import Path
    return Path(path).parent / 'remembered-session.bin'


def read_token():
    try:
        return protect(token_path().read_bytes(), decrypt=True).decode('ascii')
    except (OSError, UnicodeError):
        return None


def forget_session():
    token = read_token()
    if token:
        with get_session(write=True) as session:
            record = session.get(RememberedSession, hashlib.sha256(token.encode()).hexdigest())
            if record:
                session.delete(record)
    token_path().unlink(missing_ok=True)


def remember_session(actor):
    forget_session()
    token = secrets.token_urlsafe(32)
    encrypted = protect(token.encode())
    with get_session(write=True) as session:
        user = require_user(session, actor)
        session.add(RememberedSession(token_hash=hashlib.sha256(token.encode()).hexdigest(),
            user_id=user.id, password_version=user.password_version))
    token_path().write_bytes(encrypted)


def restore_session():
    token = read_token()
    if not token:
        token_path().unlink(missing_ok=True)
        return None
    with get_session(write=True) as session:
        record = session.get(RememberedSession, hashlib.sha256(token.encode()).hexdigest())
        user = session.get(User, record.user_id) if record else None
        if not user or not user.is_active or user.must_change_password or user.password_version != record.password_version:
            if record:
                session.delete(record)
            actor = None
        else:
            user.last_login = utcnow()
            audit(session, user.id, 'AUTO_LOGIN')
            actor = login_session(user)
    if actor is None:
        token_path().unlink(missing_ok=True)
    return actor
