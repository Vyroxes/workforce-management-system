import logging

import pytest

from app.database.database import get_session
from app.logic.auth import audit
from app.utils.logging_config import configure_logging


def test_file_logging_rotation_and_private_exception_data(tmp_path):
    logger = logging.getLogger("wms")
    path = configure_logging(tmp_path)
    try:
        logger.info("Application started")
        try:
            raise ValueError("SECRET_PASSWORD private@example.com")
        except ValueError:
            logger.exception("Database operation failed")
        contents = path.read_text(encoding="utf-8")
        assert "Application started" in contents
        assert "ValueError" in contents
        assert "SECRET_PASSWORD" not in contents
        assert "private@example.com" not in contents
        handler = logger.handlers[0]
        handler.maxBytes = 200
        for _ in range(20):
            logger.info("Rotation test entry")
        assert (tmp_path / "workforce.log.1").exists()
        assert len(list(tmp_path.glob("workforce.log*"))) <= 4
    finally:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)


def test_audit_file_logs_only_committed_metadata(system, tmp_path):
    logger = logging.getLogger("wms")
    path = configure_logging(tmp_path)
    try:
        with get_session(write=True) as session:
            audit(session, 1, "COMMITTED_TEST", "private details")
        with pytest.raises(ValueError):
            with get_session(write=True) as session:
                audit(session, 1, "ROLLED_BACK_TEST")
                raise ValueError("rollback")
        contents = path.read_text(encoding="utf-8")
        assert "COMMITTED_TEST" in contents
        assert "private details" not in contents
        assert "ROLLED_BACK_TEST" not in contents
    finally:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
