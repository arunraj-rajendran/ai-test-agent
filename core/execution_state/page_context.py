from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Optional
from playwright.async_api import Page
from .models import Snapshot, PageDiff


@dataclass
class PageContext:
    """
    Runtime context passed to all execution state detectors.

    It contains everything a detector needs to analyze
    the current UI state.
    """

    page: Page
    before: Snapshot
    after: Snapshot
    diff: Optional[PageDiff] = None

    action: str = ""
    step: Any = None