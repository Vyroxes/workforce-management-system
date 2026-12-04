from sqlalchemy import select

from app.database.database import get_session
from app.logic.auth import audit
from app.models import User
from app.security.passwords import hash_password


def seed_admin():
    with get_session(write=True) as session:
        if session.get(User, 1):
            return
        if session.scalar(select(User.id).limit(1)):
            raise RuntimeError("Brak konta ID 1 w istniejącej bazie. Wymagana kontrola bazy.")
        user = User(id=1, login="admin", password_hash=hash_password("admin"),
                    role="ADMIN", must_change_password=True, is_active=True)
        session.add(user)
        session.flush()
        audit(session, 1, "ADMIN_CREATED")