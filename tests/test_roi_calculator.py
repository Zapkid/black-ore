"""Playwright tests for the ROI calculator on https://blackore.ai/pricing.

Run against the live site (default) or the bundled mock (``--mock``):

    pytest                # hits https://blackore.ai/pricing
    pytest --mock         # hits a local replica; verifies the suite itself

``test_unreasonably_large_inputs_are_validated`` is EXPECTED TO FAIL: it
documents that the calculator accepts absurd input without validation and
renders nonsensical results. It should start passing once input
validation ships. Deselect it with ``-m "not bug"``.
"""

import re

import pytest
from playwright.sync_api import Locator, Page

from pages.roi_calculator import (
    BROKEN_OUTPUT_RE,
    RoiCalculatorPage,
    parse_numbers,
)

# An input no tax firm could plausibly mean: a quadrillion of anything.
UNREASONABLY_LARGE = 10**15
# The largest value any single calculator field could sanely hold
# (returns filed, hours, or an hourly rate).
SANE_INPUT_MAX = 10_000_000
# No savings estimate should ever exceed a trillion dollars.
SANE_OUTPUT_MAX = 1e12

VALIDATION_MESSAGE_RE = re.compile(
    r"invalid|too (?:large|high|many|big)|maximum|exceed|out of range", re.I
)


@pytest.fixture
def roi(page: Page) -> RoiCalculatorPage:
    return RoiCalculatorPage(page).open()


def _describe(control: Locator, index: int) -> str:
    for attr in ("aria-label", "name", "id", "placeholder"):
        value = control.get_attribute(attr)
        if value:
            return f"input[{attr}={value!r}]"
    return f"input #{index}"


def _bounded_values(control: Locator, low: float, high: float) -> tuple[float, float]:
    """Clamp the test values into the control's own min/max, if declared."""
    minimum = control.get_attribute("min")
    maximum = control.get_attribute("max")
    if minimum is not None:
        low = max(low, float(minimum) + 1)
    if maximum is not None:
        high = min(high, float(maximum))
        low = min(low, high / 2)
    return low, high


def _has_visible_validation(roi: RoiCalculatorPage) -> bool:
    markers = roi.section.locator(
        "[role='alert'], [aria-invalid='true'], .error, .invalid, :invalid"
    )
    if markers.count() > 0:
        return True
    return bool(VALIDATION_MESSAGE_RE.search(roi.text()))


class TestRoiCalculator:
    def test_calculator_is_present(self, roi: RoiCalculatorPage):
        """The pricing page exposes an ROI calculator with controls and results."""
        assert roi.section.count() > 0, (
            "No ROI calculator found on /pricing — expected a section with a "
            "heading mentioning ROI/savings/calculator that contains inputs."
        )
        roi.section.first.scroll_into_view_if_needed()
        assert roi.inputs.count() > 0, "ROI calculator has no input controls"
        assert roi.output_values(), "ROI calculator renders no numeric results"

    def test_defaults_produce_sane_results(self, roi: RoiCalculatorPage):
        """With untouched defaults the calculator shows well-formed numbers."""
        text = roi.text()
        assert not BROKEN_OUTPUT_RE.search(text), (
            f"Calculator renders broken values with default inputs:\n{text}"
        )
        values = parse_numbers(text)
        assert values, "No numeric results rendered for default inputs"
        assert max(values) > 0, "Default inputs should yield a positive estimate"
        assert all(v <= SANE_OUTPUT_MAX for v in values), (
            f"Default results are implausibly large: {values}"
        )

    def test_results_react_to_input_changes(self, roi: RoiCalculatorPage):
        """Editing an input recomputes the displayed results."""
        control = roi.inputs.first
        low, high = _bounded_values(control, 100, 500)

        roi.set_input(control, low)
        before = roi.text()
        roi.set_input(control, high)
        after = roi.text()

        assert before != after, (
            f"Results did not change after moving "
            f"{_describe(control, 0)} from {low} to {high}"
        )

    def test_more_workload_means_more_savings(self, roi: RoiCalculatorPage):
        """Doubling the first driver strictly increases the savings estimate."""
        control = roi.inputs.first
        low, high = _bounded_values(control, 100, 200)

        roi.set_input(control, low)
        baseline = max(roi.output_values(), default=0)
        roi.set_input(control, high)
        increased = max(roi.output_values(), default=0)

        assert increased > baseline, (
            f"Raising {_describe(control, 0)} from {low} to {high} did not "
            f"increase the estimate (before={baseline}, after={increased})"
        )

    @pytest.mark.bug
    def test_unreasonably_large_inputs_are_validated(self, roi: RoiCalculatorPage):
        """KNOWN DEFECT — EXPECTED TO FAIL until input validation ships.

        Typing an absurd value (10^15) into a calculator field should be
        rejected, clamped to a sane maximum, or flagged with a validation
        message — and the rendered results must stay plausible. Today the
        calculator accepts the value verbatim and happily projects
        quadrillion-dollar savings, which undermines trust in the estimate.
        """
        controls = roi.numeric_inputs
        assert controls.count() > 0, (
            "No free-form numeric inputs found; nothing to validate"
        )

        violations = []
        for i in range(controls.count()):
            control = controls.nth(i)
            name = _describe(control, i)
            roi.set_input(control, UNREASONABLY_LARGE)

            accepted = parse_numbers(control.input_value() or "")
            value_kept = accepted and accepted[0] > SANE_INPUT_MAX
            if value_kept and not _has_visible_validation(roi):
                violations.append(
                    f"{name}: accepted {UNREASONABLY_LARGE:,} with no "
                    f"clamping and no validation message"
                )

            text = roi.text()
            if BROKEN_OUTPUT_RE.search(text):
                violations.append(
                    f"{name}: results show NaN/Infinity/scientific notation"
                )
            absurd = [v for v in parse_numbers(text) if v > SANE_OUTPUT_MAX]
            if absurd:
                violations.append(
                    f"{name}: results exceed any plausible estimate: "
                    + ", ".join(f"{v:,.0f}" for v in absurd[:3])
                )

        assert not violations, (
            "Calculator mishandles unreasonably large input:\n- "
            + "\n- ".join(violations)
        )
