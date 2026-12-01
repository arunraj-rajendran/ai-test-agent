from agent.execution.actions.base_action import BaseAction


class VerifyTextAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        matched_element = self.elements.find_element_with_healing(
            target=step.display_target,
            context=step.context,
            element_type="text"
        )

        if matched_element:

            actual = (
                matched_element.get("text")
                or matched_element.get("directText")
                or matched_element.get("ariaLabel")
                or ""
            )

            self.report_success(
                start,
                step,
                actual=f"Found text: {actual}",
                expected=f"Text '{step.display_target}' should be visible"
            )

            return

        self.report_failure(
            start,
            step,
            actual="Text not found",
            expected=f"Text '{step.display_target}' should be visible",
            error="Text verification failed"
        )

        raise AssertionError(
            f"Unable to find text '{step.display_target}'"
        )