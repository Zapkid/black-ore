"""HTTP client for API-level tests.

Bound to the active environment's ``api_url`` by the ``api_client``
fixture. Extend with typed helpers (auth, endpoints) as the real API
surface grows.
"""

import requests

from utilities.logger import get_logger


class ApiClient:
    def __init__(self, base_url: str, timeout: float = 15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.log = get_logger("api")

    def get(self, path: str, **kwargs) -> requests.Response:
        return self._request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> requests.Response:
        return self._request("POST", path, **kwargs)

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        self.log.info("%s %s", method, url)
        kwargs.setdefault("timeout", self.timeout)
        return self.session.request(method, url, **kwargs)

    def close(self) -> None:
        self.session.close()
