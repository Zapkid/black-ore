"""Fixtures shared by UI tests."""

import pytest

from pages.pricing_page import RoiCalculatorPage
from workflows.roi_estimation import RoiEstimationFlow


@pytest.fixture
def roi(page) -> RoiCalculatorPage:
    """The ROI calculator page object, already opened."""
    return RoiCalculatorPage(page).open()


@pytest.fixture
def roi_flow(page) -> RoiEstimationFlow:
    """The ROI estimation business flow, already on the pricing page."""
    return RoiEstimationFlow(page).open()
