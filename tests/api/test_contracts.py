"""API contract tests.

Every response shape the clients depend on is captured as a JSON Schema
in api/schemas/. A backend change that renames a field, changes a type,
or drops a required property fails here — before any client discovers it
in production. Add one schema file + one test per endpoint as the API
surface grows.
"""

import json
from pathlib import Path

import allure
import pytest
from jsonschema import Draft202012Validator

SCHEMA_DIR = Path(__file__).parents[2] / "api" / "schemas"


def load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / name).read_text())


def assert_matches_schema(payload: dict, schema: dict, endpoint: str) -> None:
    errors = sorted(
        Draft202012Validator(schema).iter_errors(payload), key=str
    )
    assert not errors, (
        f"{endpoint} response violates its contract "
        f"({schema.get('title', 'schema')}):\n"
        + "\n".join(f"- {'/'.join(map(str, e.path)) or '<root>'}: {e.message}"
                    for e in errors)
    )


@pytest.mark.api
@allure.feature("API")
@allure.story("Contracts")
@allure.title("GET /health honors its response contract")
@allure.severity(allure.severity_level.CRITICAL)
def test_health_contract(api_client):
    response = api_client.get("/health")

    assert response.status_code == 200, response.text
    assert response.headers.get("Content-Type", "").startswith(
        "application/json"
    ), f"Expected JSON, got Content-Type={response.headers.get('Content-Type')!r}"
    assert_matches_schema(response.json(), load_schema("health.json"), "/health")
