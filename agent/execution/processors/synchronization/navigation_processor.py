from agent.execution.execution_context import ExecutionContext
from agent.execution.execution_services import ExecutionServices

from agent.execution.processors.base_processor import BaseProcessor


class NavigationProcessor(BaseProcessor):

    def process(
        self,
        services: ExecutionServices,
        context: ExecutionContext
    ) -> None:

        navigation = context.execution_state.navigation

        if not navigation.url_changed and not navigation.hash_changed:
            return

        if navigation.url_changed:
            print(
                f"Navigation detected: "
                f"{navigation.previous_url} -> {navigation.current_url}"
            )

        elif navigation.hash_changed:
            print(
                f"Hash navigation detected: "
                f"{navigation.previous_url} -> {navigation.current_url}"
            )

        services.page_synchronizer.wait_for_page_loaded()