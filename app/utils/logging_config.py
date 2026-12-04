import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import traceback

from app.database.database import default_database_path


class SafeFormatter(logging.Formatter):
    def formatException(self, exc_info):
        # Exception messages (especially SQL errors) can contain passwords or form data.
        frames = traceback.extract_tb(exc_info[2])
        lines = [f"  {frame.filename}:{frame.lineno} in {frame.name}" for frame in frames]
        return "\n".join([exc_info[0].__name__, *lines])


def configure_logging(directory=None):
    directory = Path(directory) if directory else default_database_path().parent / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("wms")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)
    path = directory / "workforce.log"
    handler = RotatingFileHandler(path, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(SafeFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)
    return path
