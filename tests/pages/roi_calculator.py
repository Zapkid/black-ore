"""Page object for the ROI calculator on the Black Ore pricing page.

The calculator is located heuristically (a heading mentioning ROI /
savings / calculator, promoted to the nearest container that holds form
controls) so the suite survives cosmetic markup changes. If Black Ore
adds stable ``data-testid`` hooks, tighten the locators here.
"""

import re

from playwright.sync_api import Locator, Page

ROI_HEADING_RE = re.compile(
    r"\b(roi|return on investment|calculat(e|or)|savings?)\b", re.I
)

# Matches "$1,234.56", "1,234", "12.5", optionally with a k/M/B suffix.
NUMBER_RE = re.compile(r"\$?\s*(\d[\d,]*(?:\.\d+)?)\s*([kKmMbB])?\b")

_SUFFIX = {"k": 1e3, "m": 1e6, "b": 1e9}

# Anything a currency/number readout should never contain.
BROKEN_OUTPUT_RE = re.compile(r"NaN|Infinity|undefined|null|[eE]\+\d", re.A)


def parse_numbers(text: str) -> list[float]:
    """Extract every human-formatted number from a blob of text."""
    values = []
    for digits, suffix in NUMBER_RE.findall(text):
        value = float(digits.replace(",", ""))
        if suffix:
            value *= _SUFFIX[suffix.lower()]
        values.append(value)
    return values


class RoiCalculatorPage:
    PATH = "/pricing"

    def __init__(self, page: Page):
        self.page = page

    def open(self) -> "RoiCalculatorPage":
        self.page.goto(self.PATH, wait_until="domcontentloaded")
        self.page.wait_for_load_state("networkidle")
        self._dismiss_cookie_banner()
        return self

    def _dismiss_cookie_banner(self) -> None:
        consent = self.page.get_by_role(
            "button", name=re.compile(r"^(accept|agree|allow|got it|ok)\b", re.I)
        ).first
        try:
            consent.click(timeout=2_000)
        except Exception:
            pass  # No banner — nothing to do.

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

    def set_input(self, control: Locator, value: float) -> None:
        """Set a control's value the way the app's framework will notice."""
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
