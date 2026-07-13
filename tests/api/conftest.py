"""Fixtures shared by API tests."""

import pytest

from api.client import ApiClient


@pytest.fixture(scope="session")
def api_client(api_url) -> ApiClient:
    client = ApiClient(api_url)
    yield client
    client.close()
