import time

from agent.execution.actions.base_action import BaseAction


class NavigationAction(BaseAction):

    def execute(self, step):

        value = step.value or ""

        start = self.start_timer()

        try:
            self.ctx.page.goto(
                self.ctx.executor.normalize_url(value)
            )

            self.report_success(
                start,
                step,
                "URL opened successfully",
                "URL opened successfully"
            )

        except Exception as ex:
            self.report_failure(
                start,
                step,
                "Error while launching URL",
                "URL opened successfully",
                ex
            )
            raise