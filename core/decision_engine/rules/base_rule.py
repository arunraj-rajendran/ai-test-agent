from __future__ import annotations

from abc import ABC, abstractmethod

from core.execution_state.models import ExecutionState
from core.decision_engine.decision_models import ExecutionDecision


class BaseRule(ABC):
    """
    Base class for all Decision Engine rules.

    Each rule examines the ExecutionState and decides
    whether it should produce an ExecutionDecision.
    """

    @abstractmethod
    def evaluate(
        self,
        execution_state: ExecutionState,
    ) -> ExecutionDecision | None:
        """
        Returns an ExecutionDecision if the rule applies.

        Returns:
            ExecutionDecision if the rule is triggered.
            None otherwise.
        """
        pass