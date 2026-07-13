"""Fixtures shared by database tests."""

import pytest

from db.client import DatabaseClient


@pytest.fixture(scope="session")
def db_client(database_url) -> DatabaseClient:
    client = DatabaseClient(database_url)
    yield client
    client.close()
