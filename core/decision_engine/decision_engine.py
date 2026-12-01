from __future__ import annotations

from core.decision_engine.decision_models import (
    DecisionAction,
    DecisionPriority,
    ExecutionDecision,
)
from core.decision_engine.decision_rule_registry import (
    DecisionRuleRegistry,
)


class DecisionEngine:
    """
    Evaluates the current ExecutionState and returns
    the highest-priority execution decision.
    """

    def __init__(self):

        self.rules = DecisionRuleRegistry.get_rules()

    def evaluate(
        self,
        execution_state,
    ) -> ExecutionDecision:

        decisions = []

        #
        # Execute every rule
        #
        for rule in self.rules:

            decision = rule.evaluate(
                execution_state
            )

            if decision:
                decisions.append(decision)

        #
        # No rule fired
        #
        if not decisions:

            return ExecutionDecision(
                action=DecisionAction.CONTINUE,
                priority=DecisionPriority.LOW,
                reason="Execution state is stable.",
                source="DecisionEngine",
            )

        #
        # Highest priority wins
        #
        return max(
            decisions,
            key=lambda decision: decision.priority,
        )