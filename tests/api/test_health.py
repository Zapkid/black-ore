"""API-level tests.

These skip automatically on environments with no ``api_url`` configured
(see config/environments.py). The mock environment serves /health, so
the API layer is exercised end-to-end in CI.
"""

import allure
import pytest


@pytest.mark.api
@allure.feature("API")
@allure.title("Health endpoint reports the service is up")
@allure.severity(allure.severity_level.BLOCKER)
def test_health_endpoint(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200, response.text
    assert response.json().get("status") == "ok"
