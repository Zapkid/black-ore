# Test Strategy — Black Ore public site & platform

## Scope and goals

This suite protects the **public site** (blackore.ai) and the seams the
product will grow through (API, database). The goals, in priority order:

1. **Never mislead a prospect** — the ROI calculator, pricing content,
   and lead-capture flows must be correct and trustworthy.
2. **Never look broken** — every public page loads, is navigable,
   on-topic, accessible, and reasonably fast.
3. **Model the security posture we sell** — a company selling SOC 2-grade
   AI cannot ship a marketing site with missing security headers.
4. **Fail loudly, once** — a defect produces one deduplicated, evidence-
   rich bug (screenshot, Allure report, Linear issue), not a red wall.

## Test pyramid (what lives where)

| Layer | Marker | Location | What it protects |
| --- | --- | --- | --- |
| UI behavior | `ui` | `tests/ui/` | ROI calculator logic, per-page smoke, link integrity |
| Accessibility | `a11y` | `tests/a11y/` | WCAG 2.1 A/AA on every page |
| Performance | `perf` | `tests/perf/` | Load time, LCP, page weight, request-count budgets |
| Security | `security` | `tests/security/` | Response headers, version disclosure, error hygiene |
| API contracts | `api` | `tests/api/` | Endpoint availability + JSON Schema response contracts |
| Database | `db` | `tests/db/` | Connectivity and query sanity |

Cross-cutting structure: **page objects** (`pages/`) encapsulate locators,
**workflows** (`workflows/`) compose them into business flows, **data
registries** (`data/*.json`) drive parametrized coverage so most new
coverage is a data change, not code.

## Environments

| Env | Target | Use |
| --- | --- | --- |
| `mock` | Local replica (`mock/`) rendered from the page registry | CI default; deterministic, no external dependencies |
| `prod` | https://blackore.ai | Manual/scheduled verification of the real site |
| `staging` | Staging profile | Pre-release runs; URLs via env vars |

Layers an environment does not provide (e.g. no DB access in prod) skip
automatically. `BASE_URL`/`API_URL`/`DATABASE_URL` override any profile
for ad-hoc targets (preview deploys, PR environments).

## What runs when

- **Every PR and push to main**: full suite against `mock` (~3 min).
  Deterministic by design — a red build always means a code/config
  regression, never third-party weather.
- **On demand** (`workflow_dispatch`): same suite against `prod` or
  `staging` for real-site verification.
- **Recommended addition**: a nightly scheduled `prod` run, turning the
  suite into synthetic monitoring.

## Severity and triage policy

- **Known product defects** are encoded as `@pytest.mark.bug` tests that
  assert the *correct* behavior. They are expected to fail; CI runs them
  in a dedicated step that goes red only when the defect is *fixed* —
  prompting marker removal, so documented bugs can't silently linger.
- **Accessibility**: critical/serious axe violations fail; moderate/minor
  are attached to reports as advisories.
- **Security headers**: a small required set fails the build; defense-in-
  depth headers (CSP, Referrer-Policy, Permissions-Policy) are advisories
  until the site sets them deliberately.
- **Every failure** automatically captures a full-page screenshot and, when
  `LINEAR_API_KEY` is configured, opens exactly one Linear bug per test
  (deduplicated by title) in team RKade with the failure, CI run link,
  and test id.

## Reporting

- **Allure** (`allure serve allure-results`): feature/story/severity
  taxonomy, business-level steps, screenshots, axe reports, performance
  metrics on every run (pass or fail, so trends are visible early).
- **Qase TestOps** (project *Black Ore*): results publish from CI when
  `QASE_TESTOPS_API_TOKEN` is configured.
- **Terminal**: one log line per meaningful action for humans watching a
  run live.

## Supply-chain policy

All Python dependencies are pinned to exact versions **with SHA-256
hashes** (`pip-compile --generate-hashes`); CI installs with
`--require-hashes`, so a hijacked release cannot enter the pipeline.
GitHub Actions are pinned to full commit SHAs verified against upstream
tags. Upgrades are deliberate: re-compile, review the diff, commit.

## Flakiness policy

Flaky tests are defects of the suite and get the same treatment as
product bugs: quarantine behind a marker, file an issue, fix or delete.
Design choices that keep flake out: the deterministic mock as CI target,
bounded network-idle waits, internal-links-only crawling, and heuristic
locators that don't depend on cosmetic markup.

## Adding coverage

- New page → entry in `data/pages.json` (smoke + a11y + perf + links
  coverage is automatic).
- New ROI scenario → entry in `data/roi_cases.json`.
- New endpoint → schema in `api/schemas/` + contract test.
- New user flow → workflow class in `workflows/` + test that uses it.

See `data/README.md` for registry schemas.
