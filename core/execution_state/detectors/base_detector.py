from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional
from playwright.async_api import Locator
from ..page_context import PageContext
from ..detector_models import ElementMatch


class BaseDetector(ABC):
    """
    Base class for all execution state detectors.

    Provides common Playwright helper methods so that
    individual detectors only focus on detection logic.
    """
    state_field: str
    
    @abstractmethod
    def detect(self, context: PageContext):
        """
        Detect a specific UI state.
        Returns a state model defined in models.py.
        """
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Detector Helper Methods
    # ------------------------------------------------------------------

    def is_visible(
        self,
        context: PageContext,
        selector: str
    ) -> bool:
        """
        Returns True if the selector exists and is visible.
        """

        locator = context.page.locator(selector)
        if locator.count() == 0:
            return False

        return locator.first.is_visible()

    def find_first_visible(
        self,
        context: PageContext,
        selectors: List[str]
    ) -> Optional[Locator]:
        """
        Returns the first visible locator from a list of selectors.
        """

        for selector in selectors:
            locator = context.page.locator(selector)
            if locator.count() == 0:
                continue

            if locator.first.is_visible():
                return locator.first

        return None

    # Playwright Helpers
    # ------------------
    def get_text(
        self,
        locator: Locator
    ) -> str:
        """
        Safely returns locator text.
        """

        try:
            text = locator.inner_text()
            return text.strip()
        except Exception:
            return ""

    def get_attribute(
        self,
        locator: Locator,
        name: str
    ) -> str:
        """
        Safely returns an attribute value.
        """

        try:
            value = locator.get_attribute(name)
            return value or ""
        except Exception:
            return ""

    def count(
        self,
        context: PageContext,
        selector: str
    ) -> int:
        """
        Returns element count.
        """

        try:
            return context.page.locator(selector).count()
        except Exception:
            return 0

    def get_all_text(
        self,
        context: PageContext,
        selector: str
    ) -> List[str]:
        """
        Returns text from all matching elements.
        """

        results = []
        locator = context.page.locator(selector)
        total = locator.count()

        for i in range(total):
            try:
                text = locator.nth(i).inner_text()
                text = text.strip()
                if text:
                    results.append(text)
            except Exception:
                pass

        return results

    # Element Extraction Helpers
    # --------------------------
    def extract_title(self,element: Locator) -> str:
        title_selectors = [
            "h1",
            "h2",
            "h3",
            ".modal-title",
            "[role='heading']"
        ]

        for selector in title_selectors:
            locator = element.locator(selector)
            if locator.count():
                text = self.get_text(locator.first)
                if text:
                    return text
        return ""

    def extract_message(self,element: Locator) -> str:
        try:
            text = self.get_text(element)
            return text[:500]
        except Exception:
            return ""

    def extract_buttons(self,element: Locator) -> str:
        buttons = []
        locator = element.locator("button")
        count = locator.count()
        for i in range(count):
            text = self.get_text(
                locator.nth(i)
            )
            if text:
                buttons.append(text)
        return buttons

    # ------------------------------------------------------------------
    # Snapshot Comparison Helpers
    # ------------------------------------------------------------------

    def get_new_visible_lines(
        self,
        context: PageContext
    ) -> List[str]:
        """
        Returns visible text lines that appeared after the action.
        """

        before = {
            line.strip()
            for line in context.before.visible_text.splitlines()
            if line.strip()
        }

        after = {
            line.strip()
            for line in context.after.visible_text.splitlines()
            if line.strip()
        }

        return sorted(after - before)


    def get_removed_visible_lines(
        self,
        context: PageContext
    ) -> List[str]:
        """
        Returns visible text lines that disappeared after the action.
        """

        before = {
            line.strip()
            for line in context.before.visible_text.splitlines()
            if line.strip()
        }

        after = {
            line.strip()
            for line in context.after.visible_text.splitlines()
            if line.strip()
        }

        return sorted(before - after)

    def has_text_changed(
        self,
        context: PageContext
    ) -> bool:
        """
        Returns True if visible page text changed.
        """

        return (
            context.before.visible_text
            !=
            context.after.visible_text
        )

    def contains_new_text(
        self,
        context: PageContext,
        text: str
    ) -> bool:
        """
        Returns True if the given text appeared after the action.
        """

        return text in self.get_new_visible_lines(context)