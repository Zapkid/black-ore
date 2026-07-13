# Black Ore test automation

End-to-end test infrastructure for [blackore.ai](https://blackore.ai) —
UI (Playwright), API, and database layers under one pytest suite, with
Allure reporting, Qase TestOps publishing, and automatic Linear bug
filing for failures.

## Layout

```
config/         environment profiles (prod / staging / mock)
pages/          page objects (BasePage + one class per page)
workflows/      business flows composing page objects (Allure steps live here)
utilities/      logging, parsing, Linear bug reporter
api/            HTTP client for API tests
db/             database client for DB tests
data/           data-driven test cases (+ README on adding cases)
tests/ui|api|db|a11y  test suites per layer
mock/           offline replica of the product for --env mock
```

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install --require-hashes -r requirements.txt
playwright install chromium
```

## Running

```bash
pytest --env mock          # fully offline: local page replica, /health API, sqlite DB
pytest --env prod          # against https://blackore.ai (default)
pytest --env staging       # staging profile (see config/environments.py)
pytest -m ui               # one layer only: ui / api / db / a11y
pytest -m "not bug"        # skip the known-defect test (see below)
BASE_URL=https://pr-42.preview.blackore.ai pytest   # ad-hoc target override
```

Environments live in `config/environments.py`; `BASE_URL`, `API_URL` and
`DATABASE_URL` variables override any profile. Layers that an
environment doesn't provide (e.g. no API on prod) skip automatically.

## Reports and evidence

- **Allure**: results collect in `allure-results/`; view with
  `allure serve allure-results`. Tests carry feature/story/severity and
  business-level steps (from `workflows/`) — detailed without locator noise.
- **Screenshots**: every failed UI test saves a full-page screenshot to
  `test-results/` and attaches it to its Allure report.
- **Terminal**: live one-line-per-action logs (suite banner, per-test
  start/outcome, page actions) via `log_cli` — see pytest.ini.

## Data-driven tests

- `tests/ui/test_roi_calculator_ddt.py` runs one test per case in
  `data/roi_cases.json`.
- `tests/ui/test_site_pages.py` runs a smoke battery (loads + title +
  heading, layout + links, on-topic content, lead-capture form where
  expected) against **every public page** registered in
  `data/pages.json` — home, pricing, company, security, news, the
  1040/1065/1041 product pages, schedule-a-call, and the legal pages.
  The mock server renders registered pages automatically, so covering a
  new page is a registry entry, not code.

**See `data/README.md`** for both schemas and how to add cases — no code
changes needed.

## Accessibility

`tests/a11y/test_accessibility.py` scans every registered page with
[axe-core](https://github.com/dequelabs/axe-core) against WCAG 2.1 A/AA.
Critical/serious violations fail the test (and auto-open a Linear bug
like any failure); moderate/minor findings are logged and attached to
the Allure report as advisories, so the suite stays actionable without
going red over cosmetic issues. Run just this layer with `pytest -m a11y`.

## Integrations

- **Qase TestOps** (project *Black Ore*): set the
  `QASE_TESTOPS_API_TOKEN` secret and results publish automatically from
  CI (`QASE_PROJECT_CODE` repo variable overrides the default project
  code `BO`). Locally: `QASE_MODE=testops QASE_TESTOPS_API_TOKEN=... pytest`.
  Defaults live in `qase.config.json` with mode `off`, so runs without a
  token are unaffected.
- **Linear** (team *RKade*): set the `LINEAR_API_KEY` secret and every
  failing test opens a bug titled `[auto] Failing test: <test id>` —
  exactly once: if an issue with that title already exists, it is reused,
  and its URL is attached to the test's Allure report. See
  `utilities/linear_reporter.py`.

## Dependency locking

`requirements.txt` is compiled from `requirements.in` with
`pip-compile --generate-hashes`: every package (including transitive) is
pinned to an exact version **and** SHA-256 hashes, so installs can never
silently pick up a newer or tampered release. GitHub Actions are pinned
to full commit SHAs for the same reason. Upgrades are deliberate:
re-compile, review the diff, commit.

## The intentionally failing test

`test_unreasonably_large_inputs_are_validated` (marked `@pytest.mark.bug`)
documents missing input validation: typing an unreasonably large value
(10¹⁵) into a calculator field should be rejected, clamped, or flagged —
instead the calculator accepts it and projects absurd results. The test
asserts the *correct* behavior, so it fails today and will start passing
once validation ships. CI runs it in a separate step that expects the
failure, and flips red when the defect is fixed so the marker gets removed.

## CI

`.github/workflows/tests.yml` runs on pushes to `main` and PRs against
the mock environment (no external network needed), uploads Allure results
and failure screenshots as artifacts, and activates the Qase/Linear
integrations when their secrets are configured. `workflow_dispatch` lets
you target `prod` or `staging` on demand.
