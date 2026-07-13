"""Database access for tests, bound to the environment's ``database_url``.

SQLite URLs (``sqlite:///path`` or ``sqlite:///:memory:``) work out of
the box via the standard library, which is what the mock environment
uses. To test against Postgres/MySQL, add the driver to requirements.in,
re-lock, and wire it into ``connect`` below.
"""

import sqlite3

from utilities.logger import get_logger

log = get_logger("db")


class DatabaseClient:
    def __init__(self, url: str):
        self.url = url
        scheme = url.split(":", 1)[0]
        if scheme == "sqlite":
            path = url.rsplit("///", 1)[-1] or ":memory:"
            log.info("Connecting to sqlite database %s", path)
            self._conn = sqlite3.connect(path)
        else:
            raise NotImplementedError(
                f"No driver wired for {scheme!r} databases — add it to "
                f"db/client.py and lock its package in requirements.in"
            )

    def fetch_value(self, sql: str, params: tuple = ()):
        row = self._conn.execute(sql, params).fetchone()
        return row[0] if row else None

    def fetch_all(self, sql: str, params: tuple = ()) -> list[tuple]:
        return self._conn.execute(sql, params).fetchall()

    def close(self) -> None:
        self._conn.close()
