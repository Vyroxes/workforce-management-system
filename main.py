from pathlib import Path
import argparse
import logging
import sys

from app.database.database import configure_database, default_database_path
from app.database.seed import seed_admin
from app.utils.logging_config import configure_logging
from app.web_api import DesktopApi


def main(demo=False, reset_demo=False):
    import webview

    path = default_database_path()
    if demo:
        path = path.parent / "demo" / "workforce.db"
    configure_logging(path.parent / "logs")
    configure_database(path)
    if demo:
        from app.database.demo import seed_demo
        seed_demo(reset=reset_demo)
    else:
        seed_admin()
    frontend = Path(__file__).parent / "app" / "frontend"
    title = "Workforce Management System" + (" — DEMO" if demo else "")
    webview.create_window(title, str(frontend / "index.html"), js_api=DesktopApi(),
                          width=1440, height=920, min_size=(900, 600))
    logging.getLogger("wms").info("Application started")
    try:
        webview.start(gui="edgechromium", private_mode=False,
                      storage_path=str(path.parent / "webview"))
    finally:
        logging.getLogger("wms").info("Application stopped")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Workforce Management System")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--reset-demo", action="store_true")
    args = parser.parse_args()
    if args.reset_demo and not args.demo:
        parser.error("--reset-demo wymaga --demo")
    sys.exit(main(args.demo, args.reset_demo))
