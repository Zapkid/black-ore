"""Opens a Linear bug when a test fails — exactly once per test.

Activated by setting ``LINEAR_API_KEY`` (a Linear personal API key); with
no key the module is inert. Bugs land in the team named by
``LINEAR_TEAM`` (default ``RKade``).

Deduplication: the issue title embeds the pytest node id, and creation is
skipped if the team already has an issue with that exact title — so a
test failing on every run keeps pointing at its one bug instead of
flooding the backlog. The bug and the test are cross-linked: the issue
body carries the node id and CI run URL, and conftest attaches the issue
URL to the test's Allure report.
"""

import os

import requests

from utilities.logger import get_logger

log = get_logger("linear")

API_URL = "https://api.linear.app/graphql"
TITLE_PREFIX = "[auto] Failing test: "


def enabled() -> bool:
    return bool(os.environ.get("LINEAR_API_KEY"))


def _gql(query: str, variables: dict) -> dict:
    response = requests.post(
        API_URL,
        json={"query": query, "variables": variables},
        headers={"Authorization": os.environ["LINEAR_API_KEY"]},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("errors"):
        raise RuntimeError(f"Linear API error: {payload['errors']}")
    return payload["data"]


def _team_id() -> str:
    name = os.environ.get("LINEAR_TEAM", "RKade")
    data = _gql(
        "query($name: String!) {"
        "  teams(filter: {name: {eq: $name}}) { nodes { id name } }"
        "}",
        {"name": name},
    )
    nodes = data["teams"]["nodes"]
    if not nodes:
        raise RuntimeError(f"Linear team {name!r} not found")
    return nodes[0]["id"]


def _existing_issue(team_id: str, title: str) -> dict | None:
    data = _gql(
        "query($teamId: ID!, $title: String!) {"
        "  issues(filter: {team: {id: {eq: $teamId}}, title: {eq: $title}},"
        "         first: 1) { nodes { identifier url } }"
        "}",
        {"teamId": team_id, "title": title},
    )
    nodes = data["issues"]["nodes"]
    return nodes[0] if nodes else None


def report_failure(nodeid: str, error: str, run_url: str | None) -> dict | None:
    """Ensure a Linear bug exists for this failing test; return the issue."""
    title = TITLE_PREFIX + nodeid
    team_id = _team_id()

    issue = _existing_issue(team_id, title)
    if issue:
        log.info("Linear bug already open for this test: %s", issue["identifier"])
        return issue

    description = (
        f"Automated bug for a failing test.\n\n"
        f"**Test:** `{nodeid}`\n"
        f"**CI run:** {run_url or 'local run'}\n\n"
        f"**Failure:**\n```\n{error[-1800:]}\n```\n\n"
        f"_Opened automatically by the test suite; it will not open a "
        f"duplicate while an issue with this title exists._"
    )
    data = _gql(
        "mutation($input: IssueCreateInput!) {"
        "  issueCreate(input: $input) { issue { identifier url } }"
        "}",
        {"input": {"teamId": team_id, "title": title, "description": description}},
    )
    issue = data["issueCreate"]["issue"]
    log.info("Opened Linear bug %s → %s", issue["identifier"], issue["url"])
    return issue
