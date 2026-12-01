from __future__ import annotations

from time import perf_counter
from typing import Any, Optional
from dataclasses import dataclass, asdict

from core.execution_state.models import (
    Snapshot,
    ExecutionState,
)

from core.decision_engine.decision_models import ExecutionDecision

@dataclass
class ExecutionContext:
    """
    Runtime information for a single execution step.

    A new instance is created for every step executed by the agent.
    """

    #
    # Planner Step
    #
    step: dict

    #
    # Timing
    #
    started_at: float = 0.0
    finished_at: float = 0.0

    #
    # Page snapshots
    #
    before_snapshot: Optional[Snapshot] = None
    after_snapshot: Optional[Snapshot] = None

    #
    # Execution analysis
    #
    execution_state: Optional[ExecutionState] = None
    
    #
    # Transient UI events captured during execution
    #
    transient_events: list[dict[str, Any]] | None = None

    decision: ExecutionDecision | None = None
    
    #
    # Reporting
    #
    screenshot_path: str = ""

    status: str = "NOT_STARTED"

    error: str = ""

    healed: bool = False

    retry_count: int = 0

    @property
    def duration_ms(self) -> int:

        if self.finished_at == 0:
            return 0

        return int(
            (self.finished_at - self.started_at) * 1000
        )

    def start(self):

        self.started_at = perf_counter()

        self.status = "RUNNING"

    def finish(self):

        self.finished_at = perf_counter()

        if self.status == "RUNNING":
            self.status = "PASSED"

    def fail(self, error: Exception):

        self.finished_at = perf_counter()

        self.status = "FAILED"

        self.error = str(error)

    @property
    def execution_state_dict(self):

        if self.execution_state is None:
            return None

        return asdict(
            self.execution_state
        )

    @property
    def decision_dict(self):

        if self.decision is None:
            return None

        return asdict(
            self.decision
        )

    @property
    def transient_events_dict(self):

        if self.transient_events is None:
            return []

        return self.transient_events