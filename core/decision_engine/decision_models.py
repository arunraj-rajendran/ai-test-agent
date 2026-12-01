from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum


class DecisionAction(str, Enum):
    """
    Action recommended by the Decision Engine.
    """

    CONTINUE = "continue"

    WAIT = "wait"

    RETRY = "retry"

    FAIL = "fail"

    HEAL = "heal"


class DecisionPriority(int, Enum):
    """
    Priority of competing decisions.

    Higher value wins.
    """

    LOW = 10

    NORMAL = 50

    HIGH = 80

    CRITICAL = 100


@dataclass
class ExecutionDecision:
    """
    Represents the decision produced by a rule.
    """

    action: DecisionAction

    priority: DecisionPriority

    reason: str

    source: str = ""

    wait_timeout: float = 0.0

    retry_count: int = 0

    requires_healing: bool = False

    def to_dict(self):
        return asdict(self)