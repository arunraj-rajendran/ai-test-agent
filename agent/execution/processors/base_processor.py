from abc import ABC, abstractmethod

from agent.execution.execution_context import ExecutionContext
from agent.execution.execution_services import ExecutionServices


class BaseProcessor(ABC):
    """
    Base class for all post-action processors.
    """

    @abstractmethod
    def process(
        self,
        services: ExecutionServices,
        context: ExecutionContext
    ) -> None:
        """
        Process the execution state after an action.
        """
        pass