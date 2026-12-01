from agent.execution.actions.base_action import BaseAction


class WaitForTextAction(BaseAction):

    def execute(self, step):

        self.elements.wait_for_text(
            expected_text=step.display_target,
            step_name=step.step_name,
            action=step.action,
            target=step.target,
            value=step.value,
            context=step.context,
            optional=step.optional,
            timeout=step.timeout
        )