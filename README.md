# Black Ore ROI Calculator — Playwright + pytest suite

End-to-end tests for the ROI calculator on
[https://blackore.ai/pricing](https://blackore.ai/pricing), written with
[Playwright for Python](https://playwright.dev/python/) and pytest.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Running

```bash
pytest                 # against the live site (https://blackore.ai/pricing)
pytest --headed        # watch the browser
pytest --mock          # against the bundled offline replica (mock/pricing.html)
pytest -m "not bug"    # skip the known-defect test (see below)
pytest --base-url https://staging.blackore.ai   # any other environment
```

If Playwright's managed browsers can't be installed (locked-down CI), point
the suite at an existing Chromium binary:

```bash
PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chromium pytest
```

## Test coverage

`tests/test_roi_calculator.py`:

| Test | What it checks |
| --- | --- |
| `test_calculator_is_present` | The pricing page renders an ROI calculator with input controls and numeric results |
| `test_defaults_produce_sane_results` | Default inputs yield positive, well-formed, plausible numbers (no NaN/Infinity) |
| `test_results_react_to_input_changes` | Editing an input recomputes the displayed results |
| `test_more_workload_means_more_savings` | Doubling the workload driver strictly increases the estimate |
| `test_unreasonably_large_inputs_are_validated` | **Known defect — expected to FAIL.** See below |

### The intentionally failing test

`test_unreasonably_large_inputs_are_validated` (marked `@pytest.mark.bug`)
documents missing input validation: typing an unreasonably large value
(10¹⁵) into a calculator field should be rejected, clamped, or flagged —
instead the calculator accepts it and projects absurd results
(quadrillion-dollar savings), which undermines trust in the estimate. The
test asserts the *correct* behavior, so it fails today and will start
passing once validation ships. Exclude it from a run with `-m "not bug"`.

## Design notes

- `tests/pages/roi_calculator.py` is a page object that locates the
  calculator heuristically (a heading mentioning ROI/savings/calculator,
  promoted to the nearest container holding form controls), so the suite
  tolerates cosmetic markup changes. If stable `data-testid` hooks are
  added to the page, tighten the locators there.
- `mock/pricing.html` is a minimal local replica of the calculator served
  by `pytest --mock` (see `conftest.py`). It deliberately performs no
  input validation, mirroring the live defect, so the whole suite —
  including the expected failure — can be exercised without network
  access.
