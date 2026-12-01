from agent.execution.actions.base_action import BaseAction


class ClickTableAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        # --------------------------------------------------
        # Validate required table-action data
        # --------------------------------------------------

        if not step.table:

            error = (
                "Table name is required for "
                "click_table_action"
            )

            self.report_failure(
                start,
                step,
                actual="Table name was not provided",
                expected=(
                    f"Click action '{step.action_name}' "
                    f"in the specified table"
                ),
                error=error
            )

            raise ValueError(
                error
            )

        if not step.action_name:

            error = (
                "Action name is required for "
                "click_table_action"
            )

            self.report_failure(
                start,
                step,
                actual="Action name was not provided",
                expected=(
                    f"Click an action in table "
                    f"'{step.table}'"
                ),
                error=error
            )

            raise ValueError(
                error
            )

        if not step.match:

            error = (
                "Row matching criteria are required for "
                "click_table_action"
            )

            self.report_failure(
                start,
                step,
                actual="Row matching criteria were not provided",
                expected=(
                    f"Find the row in table "
                    f"'{step.table}' and click "
                    f"'{step.action_name}'"
                ),
                error=error
            )

            raise ValueError(
                error
            )

        # --------------------------------------------------
        # Locate action inside matching table row
        # --------------------------------------------------

        action_locator = (
            self.elements.locate_table_action(
                table_name=step.table,
                expected_values=step.match,
                action_name=step.action_name
            )
        )

        if not action_locator:

            error = (
                f"Unable to locate action "
                f"'{step.action_name}' "
                f"in table '{step.table}' "
                f"for row {step.match}"
            )

            self.report_failure(
                start,
                step,
                actual="Table action was not found",
                expected=(
                    f"Click '{step.action_name}' "
                    f"in the matching row"
                ),
                error=error
            )

            raise AssertionError(
                error
            )

        # --------------------------------------------------
        # Click the action
        # --------------------------------------------------

        action_locator.click(
            timeout=step.timeout * 1000
        )

        # --------------------------------------------------
        # Report success
        # --------------------------------------------------

        self.report_success(
            start,
            step,
            actual=(
                f"Clicked table action "
                f"'{step.action_name}' "
                f"in table '{step.table}'"
            ),
            expected=(
                f"Click table action "
                f"'{step.action_name}'"
            )
        )