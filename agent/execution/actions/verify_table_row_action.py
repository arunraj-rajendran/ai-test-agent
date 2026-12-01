from agent.execution.actions.base_action import BaseAction
from agent.execution.table_matcher import TableMatcher


class VerifyTableRowAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        table_name = step.table

        expected_values = step.match

        tables = self.observer.get_tables()

        matched_table = (
            TableMatcher.find_matching_table(
                tables,
                table_name
            )
        )

        if not matched_table:

            actual = (
                f"Table '{table_name}' "
                "was not found"
            )

            expected = (
                f"Table '{table_name}' "
                "should exist"
            )

            self.report_table_failure(
                start_time=start,
                step=step,
                table_name=table_name,
                match=expected_values,
                actual=actual,
                error="Table verification failed"
            )

            raise AssertionError(
                f"Unable to find table "
                f"'{table_name}'"
            )

        matched_row = (
            TableMatcher.find_matching_row(
                matched_table,
                expected_values
            )
        )

        if matched_row:

            actual = (
                f"Matching row found: "
                f"{matched_row['cells']}"
            )

            self.report_table_success(
                start_time=start,
                step=step,
                table_name=table_name,
                match=expected_values,
                actual=actual
            )

            return

        actual = (
            "No matching row found"
        )

        self.report_table_failure(
            start_time=start,
            step=step,
            table_name=table_name,
            match=expected_values,
            actual=actual,
            error="Table row verification failed"
        )

        raise AssertionError(
            f"No matching row found in "
            f"table '{table_name}'"
        )