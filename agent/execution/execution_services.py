from dataclasses import dataclass
from typing import Any

from core.observer import UIObserver
from core.report.reporter import Reporter
from core.resolver import ElementResolver
from core.retry_manager import RetryManager
from core.report.screenshot_manager import ScreenshotManager
from core.smart_dropdown_handler import SmartDropdownHandler
from agent.locator.locator_service import LocatorService
from agent.locator.ai_locator_service import AILocatorService
from agent.synchronization.page_synchronizer import PageSynchronizer
from agent.tab.tab_manager import TabManager
from agent.execution.element_service import ElementService
from agent.observation.transient_ui_observer import TransientUIObserver


@dataclass
class ExecutionServices:
    page: any
    observer: UIObserver
    resolver: ElementResolver
    retry_manager: RetryManager
    reporter: Reporter
    screenshot_manager: ScreenshotManager
    dropdown_handler: SmartDropdownHandler
    agent_prompt: str
    executor: Any
    page_synchronizer: PageSynchronizer
    locator_service: LocatorService
    ai_locator_service: AILocatorService
    element_service: ElementService
    # Assigned after construction because TabManager depends on this context
    tab_manager: TabManager = None
    transient_ui_observer: TransientUIObserver = None