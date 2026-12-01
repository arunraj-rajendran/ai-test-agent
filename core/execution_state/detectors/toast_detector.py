from __future__ import annotations

from core.execution_state.detectors.base_detector import BaseDetector
from core.execution_state.models import (
    ToastState,
    VisibilityState,
    Severity,
)
from core.selectors.selector_utils import SelectorUtils
from core.selectors.ui_selectors import UISelectors


class ToastDetector(BaseDetector):
    """
    Detects toast / snackbar / notification messages.
    """

    state_field = "toast"

    def detect(
        self,
        context,
    ) -> ToastState:

        page = context.page

        state = ToastState()

        #
        # Find first visible toast
        #
        match = SelectorUtils.find_first_visible(
            page,
            UISelectors.TOASTS,
        )

        #
        # No toast found
        #
        if match is None:
            state.state = VisibilityState.HIDDEN
            return state

        toast = match.locator

        state.state = VisibilityState.VISIBLE
        state.selector = match.selector

        #
        # Read visible text
        #
        full_text = SelectorUtils.get_visible_text(toast)

        #
        # Try to extract title
        #
        title = (
            SelectorUtils.get_child_text(toast, ".toast-title")
            or SelectorUtils.get_child_text(toast, ".title")
            or SelectorUtils.get_child_text(toast, ".MuiAlert-title")
            or ""
        )

        state.title = title

        #
        # Determine message
        #
        if title and full_text.startswith(title):
            message = full_text[len(title):].strip()
        else:
            message = full_text

        state.message = message

        #
        # Determine severity
        #
        state.severity = self._detect_severity(
            toast,
            full_text,
        )

        return state

    def _detect_severity(
        self,
        toast,
        text: str,
    ) -> Severity:
        """
        Determines toast severity using class names,
        ARIA attributes and text.
        """

        classes = (
            SelectorUtils.get_attribute(
                toast,
                "class",
            ).lower()
        )

        role = (
            SelectorUtils.get_attribute(
                toast,
                "role",
            ).lower()
        )

        text = text.lower()

        #
        # Error
        #
        if (
            "error" in classes
            or "danger" in classes
            or "destructive" in classes
            or "error" in text
            or "failed" in text
        ):
            return Severity.ERROR

        #
        # Warning
        #
        if (
            "warning" in classes
            or "warn" in classes
            or "warning" in text
        ):
            return Severity.WARNING

        #
        # Success
        #
        if (
            "success" in classes
            or "success" in text
            or "completed" in text
            or "saved" in text
        ):
            return Severity.SUCCESS

        #
        # Generic alert
        #
        if role == "alert":
            return Severity.INFO

        return Severity.INFO