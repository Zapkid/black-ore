"""Environment profiles the suite can run against.

Select one with ``pytest --env <name>`` (or the ``TEST_ENV`` variable).
Explicit ``BASE_URL`` / ``API_URL`` / ``DATABASE_URL`` variables always win
over a profile, so one-off targets never require a code change.

``mock`` has no static URLs: conftest starts a local server and fills
``base_url``/``api_url`` in at runtime.
"""

import os

ENVIRONMENTS = {
    "prod": {
        "base_url": "https://blackore.ai",
        "api_url": None,       # no public API today; set API_URL when one exists
        "database_url": None,  # tests never get direct prod DB access
    },
    "staging": {
        "base_url": "https://staging.blackore.ai",
        "api_url": None,
        "database_url": None,
    },
    "mock": {
        "base_url": None,
        "api_url": None,
        "database_url": "sqlite:///:memory:",
    },
}

_OVERRIDES = {
    "base_url": "BASE_URL",
    "api_url": "API_URL",
    "database_url": "DATABASE_URL",
}


def resolve(name: str) -> dict:
    profile = dict(ENVIRONMENTS[name], name=name)
    for key, var in _OVERRIDES.items():
        if os.environ.get(var):
            profile[key] = os.environ[var]
    return profile
