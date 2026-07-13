# Data-driven test cases

Files in this folder feed parametrized ("data-driven") tests. Each case
becomes its own test in reports, named after the case.

## `pages.json` → `tests/ui/test_site_pages.py`

The registry of public site pages. Every entry gets the full smoke
battery (loads + title + heading, layout + links, content), and the mock
server renders each registered page automatically — so covering a new
page is just adding an entry:

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Unique slug; becomes the test id |
| `path` | yes | URL path, e.g. `/security` |
| `title_pattern` | yes | Case-insensitive regex the `<title>` must match |
| `heading_pattern` | yes | Regex a visible h1/h2 must match |
| `content_keywords` | yes | Words that must appear in the page body |
| `min_internal_links` | yes | Minimum same-site links on the page |
| `expect_form` | no | `true` if visitors must be able to submit details |

Note: the mock renders each page from the **first alternative** of the
title/heading patterns (e.g. `"demo|schedule"` → "Demo"), so keep the
most canonical wording first.

Registered pages are also picked up automatically by the accessibility
scans (`tests/a11y/`), performance budgets (`tests/perf/`), and the
internal-link crawler (`tests/ui/test_links.py`).

## `performance_budgets.json` → `tests/perf/test_performance.py`

Thresholds for the per-page performance tests:

- `default` — the budget applied to every page: `max_load_ms`
  (navigation `loadEventEnd`), `max_lcp_ms` (Largest Contentful Paint),
  `max_transfer_kb` (document + subresources), `max_requests`.
- `overrides.<page-name>` — partial budget overriding `default` for one
  page (keyed by the page's `name` in `pages.json`).

Loosen or tighten a budget by editing the JSON; the change applies on
the next run. Keep budgets honest: they should encode the experience a
prospect deserves, not whatever the site currently does.

## `roi_cases.json` → `tests/ui/test_roi_calculator_ddt.py`

One JSON object per case:

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Unique slug; becomes the test id in pytest/Allure/Qase |
| `description` | yes | What firm profile the case represents |
| `inputs` | yes | Values typed into the calculator's numeric fields, top to bottom |
| `min_savings` / `max_savings` | yes | Sanity window the largest rendered estimate must fall inside — asserted on **every** environment |
| `expected_savings_mock` | no | Exact expected estimate (±1%), asserted **only** on `--env mock` where the formula is known |

## Adding or modifying a case

1. Append (or edit) an object in `roi_cases.json`. Keep `name` unique —
   it is how the case is identified everywhere.
2. Choose a `min_savings`/`max_savings` window wide enough to survive
   product tuning of the formula, but tight enough to catch order-of-
   magnitude regressions.
3. If you want an exact assertion on the mock, compute
   `expected_savings_mock = returns × hours × 0.9 × rate` (the mock's
   formula, mirroring the "up to 90% time saved" claim).
4. Verify: `pytest tests/ui/test_roi_calculator_ddt.py --env mock -v` —
   your case appears as `test_roi_estimate_cases[<name>]`.

No test code changes are needed for new cases. If you add a *field*,
update `tests/ui/test_roi_calculator_ddt.py` to assert it and document it
here.
