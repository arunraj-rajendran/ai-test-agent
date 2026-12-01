from agent.execution.actions.base_action import BaseAction


class ClickAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        matched_element = None

        try:

            matched_element = self.require_element(
                step,
                "clickable"
            )

            locator = self.resolve_locator_with_fallback(
                matched_element,
                step,
                "clickable"
            )

            # The below If block is for the case, where the accordian can be extended only by clicking 
            # the checkbox which can identified using the span locator
            """ if matched_element.get("tag","") == "span":
                print("\nChecking any clickable input element is available in the parent element for span")
                locator = self.get_clickable_locator_for_span(locator) """

            print(
                f"Clicking "
                f"{self.elements.describe_element(matched_element)}"
            )

            print(
                f"Resolved locator : {locator}"
            )

            self.click_locator(
                locator,
                matched_element,
                step
            )

            self.report_success(
                start,
                step,
                actual=(
                    "Clicked "
                    + self.elements.describe_element(
                        matched_element
                    )
                ),
                expected=(
                    f"Click "
                    f"{step.display_target}"
                )
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=(
                    "Tried clicking "
                    + self.elements.describe_element(
                        matched_element
                    )
                ),
                expected=(
                    f"Click "
                    f"{step.display_target}"
                ),
                error=ex
            )

            if not step.optional:
                raise