from __future__ import annotations

from core.execution_state.detectors.base_detector import BaseDetector
from core.execution_state.models import (
    SpinnerState,
    VisibilityState,
)
from core.selectors.selector_utils import SelectorUtils
from core.selectors.ui_selectors import UISelectors


class SpinnerDetector(BaseDetector):
    """
    Detects whether a loading spinner or loader
    is currently visible on the page.
    """

    state_field = "spinner"

    def detect(
        self,
        context,
    ) -> SpinnerState:

        page = context.page

        state = SpinnerState()

        #
        # Find the first visible spinner
        #
        match = SelectorUtils.find_first_visible(
            page,
            UISelectors.SPINNERS,
        )

        #
        # No spinner found
        #
        if match is None:
            state.state = VisibilityState.HIDDEN
            return state

        #
        # Spinner detected
        #
        state.state = VisibilityState.VISIBLE
        state.selector = match.selector

        #
        # Capture any visible text
        #
        state.text = SelectorUtils.get_visible_text(
            match.locator
        )

        return state