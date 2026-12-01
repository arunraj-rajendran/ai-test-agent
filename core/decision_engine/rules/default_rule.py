from __future__ import annotations

from agent.decision.decision_models import (
    ExecutionDecision,
    DecisionType,
)
from agent.decision.rules.base_rule import BaseDecisionRule


class DefaultRule(BaseDecisionRule):

    priority = 9999

    def evaluate(
        self,
        context,
        state,
    ):

        return ExecutionDecision(
            decision=DecisionType.CONTINUE,
            reason="No post-execution action required."
        )