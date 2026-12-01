from __future__ import annotations

from core.decision_engine.decision_models import (
    DecisionAction,
    DecisionPriority,
    ExecutionDecision,
)
from core.decision_engine.rules.base_rule import BaseRule
from core.execution_state.models import ExecutionState


class ValidationRule(BaseRule):
    """
    Stops execution when validation errors
    are detected on the page.
    """

    def evaluate(
        self,
        execution_state: ExecutionState,
    ) -> ExecutionDecision | None:

        validation = execution_state.validation

        #
        # No validation errors
        #
        if not validation.has_errors:
            return None

        #
        # Build a meaningful reason
        #
        if validation.messages:
            reason = "; ".join(validation.messages)
        else:
            reason = "Validation errors detected."

        return ExecutionDecision(
            action=DecisionAction.FAIL,
            priority=DecisionPriority.CRITICAL,
            reason=reason,
            source=self.__class__.__name__,
        )