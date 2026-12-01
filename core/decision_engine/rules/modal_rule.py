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


class ModalRule(BaseRule):
    """
    Determines whether execution should pause because
    a blocking modal/dialog is displayed.
    """

    def evaluate(
        self,
        execution_state: ExecutionState,
    ) -> ExecutionDecision | None:

        modal = execution_state.modal

        #
        # No visible modal
        #
        if modal.state != VisibilityState.VISIBLE:
            return None

        #
        # Build reason
        #
        reason = "Blocking modal detected."

        if modal.title:
            reason = f"Modal displayed: '{modal.title}'."

        return ExecutionDecision(
            action=DecisionAction.WAIT,
            priority=DecisionPriority.HIGH,
            reason=reason,
            source=self.__class__.__name__,
        )