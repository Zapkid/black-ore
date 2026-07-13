"""Page object for the ROI calculator on the Black Ore pricing page.

The calculator is located heuristically (a heading mentioning ROI /
savings / calculator, promoted to the nearest container that holds form
controls) so the suite survives cosmetic markup changes. If Black Ore
adds stable ``data-testid`` hooks, tighten the locators here.
"""

import re

from playwright.sync_api import Locator

from pages.base_page import BasePage
from utilities.parsing import parse_numbers

ROI_HEADING_RE = re.compile(
    r"\b(roi|return on investment|calculat(e|or)|savings?)\b", re.I
)


def describe_control(control: Locator, index: int) -> str:
    """A stable human-readable name for an input, for logs and assertions."""
    for attr in ("aria-label", "name", "id", "placeholder"):
        value = control.get_attribute(attr)
        if value:
            return f"input[{attr}={value!r}]"
    return f"input #{index}"


class RoiCalculatorPage(BasePage):
    PATH = "/pricing"

    @property
    def section(self) -> Locator:
        """The container that holds both the ROI heading and its inputs."""
        heading = self.page.get_by_role("heading", name=ROI_HEADING_RE).first
        return heading.locator(
            "xpath=ancestor-or-self::*[self::section or self::form or self::div]"
            "[.//input or .//*[@role='slider'] or .//select][1]"
        )

    @property
    def inputs(self) -> Locator:
        return self.section.locator(
            "input[type='number'], input[type='text'], input[type='range'], "
            "input:not([type]), [role='slider'], [role='spinbutton']"
        )

    @property
    def numeric_inputs(self) -> Locator:
        """Free-form inputs (no browser-enforced clamping, unlike sliders)."""
        return self.section.locator(
            "input[type='number'], input[type='text'], input:not([type])"
        )

    def set_input(self, control: Locator, value: float, index: int = 0) -> None:
        """Set a control's value the way the app's framework will notice."""
        self.log.info("Setting %s to %s", describe_control(control, index), value)
        rendered = format(value, "f").rstrip("0").rstrip(".")
        if control.evaluate("el => el.type") == "range":
            # fill() rejects range inputs; go through the native setter so
            # frameworks like React observe the change.
            control.evaluate(
                """(el, v) => {
                    const set = Object.getOwnPropertyDescriptor(
                        HTMLInputElement.prototype, 'value').set;
                    set.call(el, v);
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true }));
                }""",
                rendered,
            )
        else:
            control.fill(rendered)
            control.dispatch_event("change")
        # Give the calculator a beat to recompute.
        self.page.wait_for_timeout(300)

    def text(self) -> str:
        return self.section.inner_text()

    def output_values(self) -> list[float]:
        """Every number rendered in the calculator's copy/results.

        ``inner_text`` excludes ``<input>`` values, so this is labels and
        computed readouts only.
        """
        return parse_numbers(self.text())
