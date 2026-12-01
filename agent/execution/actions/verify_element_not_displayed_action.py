from agent.execution.actions.base_action import BaseAction


class VerifyElementNotDisplayedAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        expected = (
            f"Element '{step.display_target}' "
            f"should not be displayed"
        )

        actual = ""

        try:

            # ------------------------------------------
            # Determine element type
            # ------------------------------------------

            element_type = (
                getattr(step, "element_type", "")
                or (
                    "field"
                    if step.action == "verify_field_not_displayed"
                    else ""
                )
            )

            if (
                not element_type
                and not step.selector
            ):

                raise ValueError(
                    "Element type is required for reliable "
                    "negative visibility verification. "
                    f"Target: '{step.display_target}'"
                )

            # ------------------------------------------
            # Inspect element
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
            # Element not found
            # ------------------------------------------

            if status == "NOT_FOUND":

                actual = (
                    f"Element '{step.display_target}' "
                    f"was not found in the inspected DOM"
                )

                self.report_success(
                    start,
                    step,
                    actual=actual,
                    expected=expected
                )

                return

            # ------------------------------------------
            # Validate inspection result
            # ------------------------------------------

            if status != "FOUND":

                actual = (
                    f"Unexpected inspection status: {status}"
                )

                raise AssertionError(actual)

            if count != len(result["matches"]):

                actual = (
                    "Element inspection returned "
                    "an inconsistent match count"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Check all matching elements
            # ------------------------------------------

            visible_matches = [
                match
                for match in result["matches"]
                if match.get("visible", False)
            ]

            if visible_matches:

                actual = (
                    f"Element '{step.display_target}' "
                    f"is displayed. "
                    f"Found {count} matching element(s), "
                    f"of which {len(visible_matches)} "
                    f"are visible."
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # All matching elements are hidden
            # ------------------------------------------

            actual = (
                f"Element '{step.display_target}' "
                f"is not displayed. "
                f"Found {count} matching element(s), "
                f"all hidden."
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
                    f"Unable to verify visibility of "
                    f"'{step.display_target}'"
                ),
                expected=expected,
                error=ex
            )

            if not step.optional:
                raise