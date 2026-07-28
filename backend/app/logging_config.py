"""Structured (key=value) logging setup, per T-102 AC.

Not to be confused with app/utils/audit_logger.py, which writes the
domain-level `audit_logs` DB table (citations/reasoning for judges) --
this configures Python's stdlib `logging` for operational/debug output.
"""
import logging
import sys

from app.config import settings

LOG_FORMAT = (
    "%(asctime)s level=%(levelname)s logger=%(name)s "
    "msg=%(message)s"
)


def configure_logging() -> None:
    level = logging.DEBUG if settings.APP_ENV == "development" else logging.INFO

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%Y-%m-%dT%H:%M:%S%z"))

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers = [handler]

    # uvicorn's own loggers otherwise bypass this format
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(name)
        uv_logger.handlers = [handler]
        uv_logger.propagate = False
