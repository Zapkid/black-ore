"""Database-level tests.

These skip automatically on environments with no ``database_url``
configured (see config/environments.py). The mock environment uses an
in-memory SQLite database so the DB layer is exercised in CI; point
``DATABASE_URL`` at a real backend (and wire its driver in db/client.py)
to run them against staging.
"""

import allure
import pytest


@pytest.mark.db
@allure.feature("Database")
@allure.title("Database accepts connections and answers queries")
@allure.severity(allure.severity_level.BLOCKER)
def test_database_answers_queries(db_client):
    assert db_client.fetch_value("SELECT 1") == 1
