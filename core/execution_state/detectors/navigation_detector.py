from __future__ import annotations

from core.execution_state.detectors.base_detector import BaseDetector
from core.execution_state.models import NavigationState


class NavigationDetector(BaseDetector):
    """
    Detects navigation-related changes between two page snapshots.
    """

    state_field = "navigation"

    def detect(self, context) -> NavigationState:

        diff = context.diff

        state = NavigationState(
            previous_url=diff.previous_url,
            current_url=diff.current_url,
            url_changed=diff.url_changed,
        )

        # No navigation
        if not diff.url_changed:
            return state

        previous = diff.previous_url or ""
        current = diff.current_url or ""

        previous_base = previous.split("#")[0]
        current_base = current.split("#")[0]

        # Only the fragment changed
        if previous_base == current_base:
            state.hash_changed = True

        return state