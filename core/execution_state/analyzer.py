from __future__ import annotations

from core.execution_state.detector_registry import DetectorRegistry

from .models import ExecutionState
from .page_context import PageContext
from .differ import PageDiffer

class ExecutionAnalyzer:

    def __init__(self):
        self.page_differ = PageDiffer()
        self.detectors = DetectorRegistry.get_detectors()
    
    def analyze(
        self,
        page,
        before,
        after,
        step=None
    ):

        diff = self.page_differ.compare(
            before,
            after
        )

        context = PageContext(
            page=page,
            before=before,
            after=after,
            diff=diff,
            action=getattr(step, "action", "") if step else "",
            step=step
        )

        state = ExecutionState()
        state.page_diff = diff

        for detector in self.detectors:
            result = detector.detect(
                context
            )

            setattr(
                state,
                detector.state_field,
                result
            )

        return state