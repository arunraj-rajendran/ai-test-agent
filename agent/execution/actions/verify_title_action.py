import time

from agent.execution.actions.base_action import BaseAction


class VerifyTitleAction(BaseAction):

    def execute(self, step):
        value = step.value or ""
        start = self.start_timer()
        actual_title = self.ctx.page.title()
        print(f"Actual title: {actual_title}")
        if actual_title == value:
            print("✅ Title verification passed")
            self.report_success(
                start,
                step,
                f"Page title is {actual_title}",
                f"Page title should be {value}"
            )
            return

        print("❌ Title verification failed")
        self.report_failure(
            start,
            step,
            f"Page title is {actual_title}",
            f"Page title should be {value}",
            "Title mismatch"
        )
        raise AssertionError(
            f"Expected '{value}', got '{actual_title}'"
        )