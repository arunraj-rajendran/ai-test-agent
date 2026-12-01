from agent.execution.actions.base_action import BaseAction


class VerifyElementDisabledAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        expected = (
            f"Element '{step.display_target}' "
            f"should be disabled"
        )

        actual = ""

        try:

            print(
                f"\nVerifying element disabled: "
                f"{step.display_target}"
            )

            # ------------------------------------------
            # Determine element type
            # ------------------------------------------

            element_type = getattr(
                step,
                "element_type",
                ""
            )

            # ------------------------------------------
            # Inspect element state
            # ------------------------------------------

            result = self.elements.inspect_element_state(
                target=step.display_target,
                context=step.context,
                selector=step.selector,
                element_type=element_type
            )

            print(
                f"Element inspection result: {result}"
            )

            status = result["status"]
            count = result["count"]
            visible_count = result["visible_count"]

            # ------------------------------------------
            # Incomplete DOM inspection
            # ------------------------------------------
            if status == "INSPECTION_INCOMPLETE":
                frame_errors = result.get(
                    "frame_errors",
                    []
                )

                actual = (
                    f"Unable to complete verification of "
                    f"'{step.display_target}'. "
                    f"{len(frame_errors)} frame(s) "
                    f"could not be inspected."
                )

                print(
                    f"Frame inspection errors: "
                    f"{frame_errors}"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Context could not be identified
            # ------------------------------------------
            if status == "CONTEXT_NOT_FOUND":
                actual = (
                    f"Unable to identify context "
                    f"'{step.context}' for element "
                    f"'{step.display_target}'"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Only inactive elements found
            # ------------------------------------------

            if status == "INACTIVE_ONLY":

                actual = (
                    f"Element '{step.display_target}' "
                    f"was found only inside inactive "
                    f"UI containers. "
                    f"Unable to verify disabled state."
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Element not found
            # ------------------------------------------

            if status == "NOT_FOUND" or count == 0:

                actual = (
                    f"Element '{step.display_target}' "
                    f"was not found"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Ambiguous element identification
            # ------------------------------------------

            if status == "AMBIGUOUS" or count > 1:

                actual = (
                    f"Multiple elements matched "
                    f"'{step.display_target}' "
                    f"({count} matches)"
                )

                raise AssertionError(
                    actual +
                    ". Provide additional context."
                )

            # ------------------------------------------
            # Element must be visible
            # ------------------------------------------

            if visible_count == 0:

                actual = (
                    f"Element '{step.display_target}' "
                    f"is not displayed"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Check disabled state
            # ------------------------------------------

            match = result["matches"][0]

            is_disabled = match.get(
                "disabled",
                False
            )

            if not is_disabled:

                actual = (
                    f"Element '{step.display_target}' "
                    f"is enabled"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Verification passed
            # ------------------------------------------

            actual = (
                f"Element '{step.display_target}' "
                f"is disabled"
            )

            self.report_success(
                start,
                step,
                actual=actual,
                expected=expected
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=(
                    actual or
                    f"Unable to verify disabled state of "
                    f"'{step.display_target}'"
                ),
                expected=expected,
                error=ex
            )

            if not step.optional:
                raise