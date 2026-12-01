from __future__ import annotations

from core.decision_engine.decision_models import (
    DecisionAction,
    DecisionPriority,
    ExecutionDecision,
)
from core.decision_engine.rules.base_rule import BaseRule
from core.execution_state.models import ExecutionState


class NavigationRule(BaseRule):
    """
    Determines whether execution should wait because
    the page navigated after an action.
    """

    DEFAULT_WAIT_TIMEOUT = 10

    def evaluate(
        self,
        execution_state: ExecutionState,
    ) -> ExecutionDecision | None:

        navigation = execution_state.navigation

        #
        # No navigation detected
        #
        if not navigation.url_changed:
            return None

        reason = (
            f"Navigation detected "
            f"({navigation.previous_url} -> {navigation.current_url})."
        )

        #
        # Only hash changed
        #
        if navigation.hash_changed:
            reason = "Page hash changed."

        return ExecutionDecision(
            action=DecisionAction.WAIT,
            priority=DecisionPriority.NORMAL,
            reason=reason,
            source=self.__class__.__name__,
            wait_timeout=self.DEFAULT_WAIT_TIMEOUT,
        )