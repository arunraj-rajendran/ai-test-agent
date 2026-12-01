from agent.execution.execution_context import ExecutionContext
from agent.execution.execution_services import ExecutionServices
from agent.execution.processors.processor_registry import ProcessorRegistry


class PostActionProcessor:
    def __init__(self):

        self.processors = ProcessorRegistry.get_processors()

    def process(

        self,

        services: ExecutionServices,

        context: ExecutionContext

    ) -> None:

        for processor in self.processors:

            processor.process(

                services,

                context

            )