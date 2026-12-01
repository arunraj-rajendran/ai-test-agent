from agent.execution.execution_context import ExecutionContext
from agent.execution.execution_services import ExecutionServices

from agent.execution.processors.base_processor import BaseProcessor
from core.execution_state.models import VisibilityState


class SpinnerProcessor(BaseProcessor):

    def process(
        self,
        services: ExecutionServices,
        context: ExecutionContext
    ) -> None:

        spinner = context.execution_state.spinner

        if spinner.state != VisibilityState.VISIBLE:
            return

        print("Spinner detected. Waiting for it to disappear...")

        services.page_synchronizer.wait_for_page_loaded()