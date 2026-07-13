"""One logger factory for the whole suite.

Handlers/levels/format come from pytest's ``log_cli`` settings in
pytest.ini, so this stays a thin namespace helper. Keep test logs at the
"one line per meaningful action" level — enough to follow a run in the
terminal, not a trace of every locator.
"""

import logging


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"blackore.{name}")
