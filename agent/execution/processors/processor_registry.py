from agent.execution.processors.synchronization.navigation_processor import NavigationProcessor
from .synchronization.spinner_processor import SpinnerProcessor


class ProcessorRegistry:

    @staticmethod
    def get_processors():
        return [
            SpinnerProcessor(),
            NavigationProcessor(),
        ]