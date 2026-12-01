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
    Severity,
)


class ToastRule(BaseRule):
    """
    Determines whether an error toast should stop execution.
    """

    def evaluate(
        self,
        execution_state: ExecutionState,
    ) -> ExecutionDecision | None:

        toast = execution_state.toast

        #
        # No visible toast
        #
        if toast.state != VisibilityState.VISIBLE:
            return None

        #
        # Ignore success/info/warning toasts
        #
        if toast.severity != Severity.ERROR:
            return None

        #
        # Build reason
        #
        reason = toast.message or "Error notification displayed."

        if toast.title:
            reason = f"{toast.title}: {reason}"

        return ExecutionDecision(
            action=DecisionAction.FAIL,
            priority=DecisionPriority.HIGH,
            reason=reason,
            source=self.__class__.__name__,
        )