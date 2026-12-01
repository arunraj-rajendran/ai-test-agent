from __future__ import annotations

from core.execution_state.detectors.base_detector import BaseDetector
from core.execution_state.models import ValidationState
from core.selectors.selector_utils import SelectorUtils
from core.selectors.ui_selectors import UISelectors


class ValidationDetector(BaseDetector):
    """
    Detects validation errors displayed on the current page.
    """

    state_field = "validation"

    def detect(self, context) -> ValidationState:

        page = context.page

        state = ValidationState()

        #
        # Validation messages
        #
        message_elements = SelectorUtils.find_all_visible(
            page,
            UISelectors.VALIDATION_MESSAGES,
        )

        for element in message_elements:

            text = SelectorUtils.get_visible_text(element)

            if text and text not in state.messages:
                state.messages.append(text)

        #
        # Invalid input fields
        #
        invalid_fields = SelectorUtils.find_all_visible(
            page,
            UISelectors.INVALID_FIELDS,
        )

        for field in invalid_fields:

            #
            # Prefer name attribute
            #
            field_name = SelectorUtils.get_attribute(
                field,
                "name",
            )

            #
            # Fallback to id
            #
            if not field_name:
                field_name = SelectorUtils.get_attribute(
                    field,
                    "id",
                )

            #
            # Fallback to placeholder
            #
            if not field_name:
                field_name = SelectorUtils.get_attribute(
                    field,
                    "placeholder",
                )

            #
            # Last resort
            #
            if not field_name:
                field_name = "<unknown>"

            if field_name not in state.invalid_fields:
                state.invalid_fields.append(field_name)

        state.has_errors = (
            len(state.messages) > 0
            or len(state.invalid_fields) > 0
        )

        return state