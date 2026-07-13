# Data-driven test cases

Files in this folder feed parametrized ("data-driven") tests. Each case
becomes its own test in reports, named after the case.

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
