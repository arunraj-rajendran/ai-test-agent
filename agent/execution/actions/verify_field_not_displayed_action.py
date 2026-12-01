from agent.execution.actions.base_action import BaseAction


class VerifyFieldNotDisplayedAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        expected = (
            f"Field '{step.display_target}' "
            f"should not be displayed"
        )

        actual = ""

        try:

            print(
                f"\nVerifying field not displayed: "
                f"{step.display_target}"
            )

            # ------------------------------------------
            # Inspect field
            # ------------------------------------------

            result = self.elements.inspect_field_visibility(
                target=step.display_target,
                context=step.context,
                selector=step.selector
            )

            print(
                f"Field inspection result: {result}"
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
            # Inspect inactive matches for visibility
            # ------------------------------------------
            inactive_matches = result.get(
                "inactive_matches",
                []
            )

            visible_inactive_matches = [
                match
                for match in inactive_matches
                if match.get("visible", False)
            ]

            if visible_inactive_matches:
                actual = (
                    f"Element '{step.display_target}' "
                    f"has {len(visible_inactive_matches)} "
                    f"CSS-visible match(es) inside "
                    f"inactive UI containers. "
                    f"Cannot confirm that the element "
                    f"is not displayed."
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Only hidden inactive elements found
            # ------------------------------------------

            if status == "INACTIVE_ONLY":

                actual = (
                    f"Element '{step.display_target}' "
                    f"is not displayed. "
                    f"All matching elements belong to "
                    f"inactive containers and are hidden."
                )

                self.report_success(
                    start,
                    step,
                    actual=actual,
                    expected=expected
                )

                return

            # ------------------------------------------
            # Ambiguous field identification
            # ------------------------------------------
            if status == "AMBIGUOUS":
                raise AssertionError(
                    f"Multiple fields matched "
                    f"'{step.display_target}'. "
                    f"Provide context to identify "
                    f"the required field."
                )

            # ------------------------------------------
            # Field not found
            # ------------------------------------------
            if status == "NOT_FOUND":
                actual = (
                    f"Field '{step.display_target}' "
                    f"was not found in the DOM"
                )

                self.report_success(
                    start,
                    step,
                    actual=actual,
                    expected=expected
                )

                return

            # ------------------------------------------
            # Field is visible
            # ------------------------------------------
            if visible_count > 0:
                actual = (
                    f"Field '{step.display_target}' "
                    f"is displayed "
                    f"({visible_count} visible match(es))"
                )

                raise AssertionError(actual)

            # ------------------------------------------
            # Field exists but is hidden
            # ------------------------------------------

            actual = (
                f"Field '{step.display_target}' "
                f"exists in the DOM but is not displayed"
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
                    f"Unable to verify that "
                    f"'{step.display_target}' "
                    f"is not displayed"
                ),
                expected=expected,
                error=ex
            )

            if not step.optional:
                raise