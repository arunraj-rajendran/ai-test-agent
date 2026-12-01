from __future__ import annotations

from typing import List, Optional
from dataclasses import dataclass
from playwright.sync_api import Locator, Page

@dataclass
class SelectorMatch:
    """
    Represents a successfully matched selector.
    """

    selector: str
    locator: Locator

class SelectorUtils:
    """
    Utility methods for working with reusable UI selectors.

    These helpers are intentionally generic and contain no
    detector-specific logic.
    """

    @staticmethod
    def find_first_visible(
        page: Page,
        selectors: List[str],
    ) -> Optional[SelectorMatch]:
        """
        Returns the first visible element and the selector
        that matched it.
        """

        for selector in selectors:

            try:

                locator = page.locator(selector)

                count = locator.count()

                for index in range(count):

                    candidate = locator.nth(index)

                    if candidate.is_visible():

                        return SelectorMatch(
                            selector=selector,
                            locator=candidate,
                        )

            except Exception:
                continue

        return None

    @staticmethod
    def find_all_visible(
        page: Page,
        selectors: List[str],
    ) -> List[Locator]:
        """
        Returns all visible elements matching the selectors.
        """

        elements: List[Locator] = []

        for selector in selectors:

            try:
                locator = page.locator(selector)

                count = locator.count()

                for index in range(count):

                    candidate = locator.nth(index)

                    if candidate.is_visible():
                        elements.append(candidate)

            except Exception:
                continue

        return elements

    @staticmethod
    def element_exists(
        page: Page,
        selectors: List[str],
    ) -> bool:
        """
        Returns True if at least one visible element exists.
        """

        return (
            SelectorUtils.find_first_visible(
                page,
                selectors,
            )
            is not None
        )

    @staticmethod
    def get_visible_text(
        locator: Optional[Locator],
    ) -> str:
        """
        Safely returns the visible text of a locator.
        """

        if locator is None:
            return ""

        try:
            return locator.inner_text().strip()
        except Exception:
            return ""

    @staticmethod
    def get_attribute(
        locator: Optional[Locator],
        attribute: str,
    ) -> str:
        """
        Safely returns an attribute value.
        """

        if locator is None:
            return ""

        try:
            value = locator.get_attribute(attribute)
            return value or ""
        except Exception:
            return ""

    @staticmethod
    def get_child_text(
        locator: Optional[Locator],
        selector: str,
    ) -> str:
        """
        Returns the text of the first visible child matching
        the supplied selector.
        """

        if locator is None:
            return ""

        try:

            child = locator.locator(selector)

            count = child.count()

            for index in range(count):

                candidate = child.nth(index)

                if candidate.is_visible():
                    return candidate.inner_text().strip()

        except Exception:
            pass

        return ""

    @staticmethod
    def get_child_texts(
        locator: Optional[Locator],
        selector: str,
    ) -> List[str]:
        """
        Returns all visible child texts.
        """

        texts: List[str] = []

        if locator is None:
            return texts

        try:

            child = locator.locator(selector)

            count = child.count()

            for index in range(count):

                candidate = child.nth(index)

                if candidate.is_visible():

                    text = candidate.inner_text().strip()

                    if text:
                        texts.append(text)

        except Exception:
            pass

        return texts


    