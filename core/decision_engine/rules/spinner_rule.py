from __future__ import annotations

from core.decision_engine.decision_models import (
    DecisionAction,
    DecisionPriority,
    ExecutionDecision,
)
from core.decision_engine.rules.base_rule import BaseRule
from core.execution_state.models import (
    ExecutionState,
    VisibilityState,
)


class SpinnerRule(BaseRule):
    """
    Decides whether execution should wait
    because a loading spinner is visible.
    """

    DEFAULT_WAIT_TIMEOUT = 10

    def evaluate(
        self,
        execution_state: ExecutionState,
    ) -> ExecutionDecision | None:

        spinner = execution_state.spinner

        #
        # No spinner visible
        #
        if spinner.state != VisibilityState.VISIBLE:
            return None

        #
        # Spinner detected
        #
        return ExecutionDecision(
            action=DecisionAction.WAIT,
            priority=DecisionPriority.HIGH,
            reason="Loading spinner is visible.",
            source=self.__class__.__name__,
            wait_timeout=self.DEFAULT_WAIT_TIMEOUT,
        )