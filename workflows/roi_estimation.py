"""Business flow: estimate savings with the pricing-page ROI calculator.

Workflows compose page objects into the steps a real user takes. Tests
call workflows for business scenarios and drop to page objects only for
low-level, single-control checks. Allure steps live at this level so
reports read as user actions, not locator noise.
"""

import allure
from playwright.sync_api import Page

from pages.pricing_page import RoiCalculatorPage
from utilities.logger import get_logger

log = get_logger("workflow.roi")


class RoiEstimationFlow:
    def __init__(self, page: Page):
        self.calculator = RoiCalculatorPage(page)

    @allure.step("Open the ROI calculator on the pricing page")
    def open(self) -> "RoiEstimationFlow":
        self.calculator.open()
        return self

    @allure.step("Estimate savings for inputs {values}")
    def estimate(self, values: list[float]) -> list[float]:
        """Type ``values`` into the calculator's fields (top to bottom) and
        return every number it renders back."""
        controls = self.calculator.numeric_inputs
        count = min(len(values), controls.count())
        for i in range(count):
            self.calculator.set_input(controls.nth(i), values[i], index=i)
        outputs = self.calculator.output_values()
        log.info("Inputs %s → rendered numbers %s", values[:count], outputs)
        return outputs
