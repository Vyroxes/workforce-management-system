from contextlib import contextmanager
from pathlib import Path
import logging
import os
import sys

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass

def default_database_path():
    if getattr(sys, "frozen", False):
        root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "WorkforceManagement"
    else:
        root = Path(__file__).resolve().parents[2] / "data"
    root.mkdir(parents=True, exist_ok=True)
    return root / "workforce.db"

engine = None
SessionLocal = None

def configure_database(path=None):
    global engine, SessionLocal
    if engine is not None:
        engine.dispose()
    path = Path(path) if path else default_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path.as_posix()}", connect_args={"timeout": 15}, hide_parameters=True)

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=15000")

    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    from app import models
    Base.metadata.create_all(engine)

@contextmanager
def get_session(write=False):
    if SessionLocal is None:
        raise RuntimeError("Baza danych nie została zainicjalizowana.")
    with SessionLocal() as session:
        if write:
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        try:
            yield session
            session.commit()
            for user_id, action in session.info.pop("audit_events", []):
                logging.getLogger("wms.audit").info("user_id=%s action=%s", user_id, action)
        except Exception:
            session.rollback()
            raise
