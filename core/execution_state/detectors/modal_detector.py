from __future__ import annotations

from core.execution_state.detectors.base_detector import BaseDetector
from core.execution_state.models import (
    ModalState,
    VisibilityState,
)
from core.selectors.selector_utils import SelectorUtils
from core.selectors.ui_selectors import UISelectors


class ModalDetector(BaseDetector):
    """
    Detects modal/dialog windows displayed in the DOM.
    """

    state_field = "modal"

    def detect(
        self,
        context,
    ) -> ModalState:

        page = context.page

        state = ModalState()

        #
        # Find the first visible modal
        #
        match = SelectorUtils.find_first_visible(
            page,
            UISelectors.MODALS,
        )

        #
        # No modal found
        #
        if match is None:
            state.state = VisibilityState.HIDDEN
            return state

        modal = match.locator

        state.state = VisibilityState.VISIBLE
        state.selector = match.selector

        #
        # -------------------------------
        # Title
        # -------------------------------
        #
        state.title = (
            SelectorUtils.get_child_text(modal, "h1")
            or SelectorUtils.get_child_text(modal, "h2")
            or SelectorUtils.get_child_text(modal, "h3")
            or SelectorUtils.get_child_text(modal, ".modal-title")
            or SelectorUtils.get_child_text(modal, ".MuiDialogTitle-root")
            or SelectorUtils.get_child_text(modal, ".ant-modal-title")
            or SelectorUtils.get_child_text(modal, ".p-dialog-title")
            or ""
        )

        #
        # -------------------------------
        # Buttons
        # -------------------------------
        #
        buttons = []

        button_locator = modal.locator(
            "button, input[type='button'], input[type='submit']"
        )

        try:

            count = button_locator.count()

            for index in range(count):

                button = button_locator.nth(index)

                if not button.is_visible():
                    continue

                text = button.inner_text().strip()

                if not text:

                    text = (
                        button.get_attribute("value")
                        or ""
                    ).strip()

                if text and text not in buttons:
                    buttons.append(text)

        except Exception:
            pass

        state.buttons = buttons

        #
        # Primary button
        #
        if buttons:
            state.primary_button = buttons[0]

        #
        # -------------------------------
        # Message
        # -------------------------------
        #
        full_text = SelectorUtils.get_visible_text(modal)

        #
        # Remove title from message
        #
        if state.title and full_text.startswith(state.title):

            full_text = full_text[len(state.title):].strip()

        #
        # Remove button captions
        #
        for button in buttons:

            full_text = full_text.replace(
                button,
                ""
            )

        state.message = " ".join(full_text.split())

        return state