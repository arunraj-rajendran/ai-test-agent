from agent.execution.actions.base_action import BaseAction
from datetime import datetime, date
import re

class TypeAction(BaseAction):

    def execute(self, step):
        start = self.start_timer()
        matched_element = None
        try:
            # ==========================================
            # NATIVE HTML DATE INPUT HANDLING
            # ==========================================
            native_date_locator = self.get_native_date_locator(
                step
            )
            if native_date_locator is not None:
                print(
                    f"Native date input detected: "
                    f"{step.display_target}"
                )
                normalized_date = self.fill_native_date(
                    native_date_locator,
                    step.value
                )
                print(
                    f"Selected date: {normalized_date}"
                )
                self.report_success(
                    start,
                    step,
                    actual=(
                        f"Selected date '{normalized_date}' "
                        f"in {step.display_target}"
                    ),
                    expected=(
                        f"Select date '{step.value}' "
                        f"in {step.display_target}"
                    )
                )
                return

            matched_element = self.find_element(
                target=step.display_target,
                context=step.context,
                element_type="input"
            )

            locator = self.resolve_locator_with_fallback(
                matched_element,
                step,
                "input"
            )

            print(
                f"Typing into "
                f"{self.elements.describe_element(matched_element)}"
            )

            print(f"Resolved locator : {locator}")
            try:
                locator.first.click(force=True)
                role = locator.first.get_attribute(
                        "role"
                    )
                self.elements.fill(
                    locator,
                    step.value
                )
                if role != "combobox" or step.blur:
                    self.elements.blur(locator)

            except Exception:
                pass

            #self.sync.wait_for_dom_stable()

            self.report_success(
                start,
                step,
                actual=(
                    f"Entered '{step.value}' into "
                    f"{self.elements.describe_element(matched_element)}"
                ),
                expected=(
                    f"Enter '{step.value}' into "
                    f"{step.display_target}"
                )
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=(
                    f"Tried entering '{step.value}' into "
                    f"{self.elements.describe_element(matched_element)}"
                ),
                expected=(
                    f"Enter '{step.value}' into "
                    f"{step.display_target}"
                ),
                error=ex
            )

            raise

    def normalize_date(self, value):
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d")
        if isinstance(value, date):
            return value.isoformat()
        value = str(value).strip()
        formats = [
            "%Y-%m-%d",
            "%d-%b-%Y",
            "%d-%B-%Y",
            "%d/%m/%Y",
            "%d.%m.%Y",
            "%d %b %Y",
            "%d %B %Y"
        ]

        for fmt in formats:
            try:
                parsed = datetime.strptime(value, fmt)
                return parsed.strftime("%Y-%m-%d")
            except ValueError:
                continue

        raise ValueError(
            f"Unsupported date format: {value}"

        )

    def get_native_date_locator(self, step):
        target = (step.display_target or "").strip()
        date_inputs = self.page.locator(
            'input[type="date"]'
        )
        if date_inputs.count() == 0:
            return None

        # First, try the exact accessible label.
        if target:
            locator = self.page.get_by_label(
                target,
                exact=True
            ).and_(
                self.page.locator('input[type="date"]')
            )
            if locator.count() == 1:
                return locator
        # Generic calendar selection:
        # Use the native input only when unambiguous.
        generic_targets = {
            "select date",
            "date picker",
            "calendar",
            "date"
        }
        if target.lower() in generic_targets:
            if date_inputs.count() == 1:
                return date_inputs

        return None

    def fill_native_date(self, locator, value):
        normalized_date = self.normalize_date(value)
        locator.fill(normalized_date)
        actual_value = locator.input_value()
        if actual_value != normalized_date:
            raise AssertionError(
                f"Date selection failed. "
                f"Expected: {normalized_date}, "
                f"Actual: {actual_value}"
            )
        return normalized_date