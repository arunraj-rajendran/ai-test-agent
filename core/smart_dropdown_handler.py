import re

from playwright.sync_api import Page, TimeoutError


class SmartDropdownHandler:

    def __init__(self, page: Page):
        self.page = page

    def select(self, target_text: str) -> bool:
        """
        Main entry point.

        Example:
            SmartDropdownHandler(page).select("United States")
        """

        print(f"Selecting dropdown option: {target_text}")

        if self._direct_click(target_text):
            return True

        if self._scroll_and_click(target_text):
            return True

        if self._progressive_scroll(target_text):
            return True

        if self._type_search(target_text):
            return True

        if self._keyboard_navigation(target_text):
            return True

        if self._js_click(target_text):
            return True

        raise Exception(
            f"Unable to select dropdown option: {target_text}"
        )

    # ---------------------------------------------------------
    # Strategy 1
    # ---------------------------------------------------------

    def _direct_click(self, target_text: str) -> bool:
        try:
            locator = self._find_option(target_text)

            if locator.count() > 0:
                locator.first.click(timeout=2000)
                print("✓ Direct click succeeded")
                return True

        except Exception:
            pass

        return False

    # ---------------------------------------------------------
    # Strategy 2
    # ---------------------------------------------------------

    def _scroll_and_click(self, target_text: str) -> bool:
        try:
            locator = self._find_option(target_text)

            if locator.count() == 0:
                return False

            locator.first.scroll_into_view_if_needed(timeout=2000)
            locator.first.click(timeout=2000)

            print("✓ Scroll into view succeeded")
            return True

        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 3
    # ---------------------------------------------------------

    def _progressive_scroll(self, target_text: str) -> bool:

        try:
            listboxes = self.page.locator(
                '[role="listbox"]'
            )

            if listboxes.count() == 0:
                return False

            listbox = listboxes.last

            previous_top = -1

            for _ in range(40):

                locator = self._find_option(target_text)

                if locator.count() > 0:
                    try:
                        locator.first.scroll_into_view_if_needed()
                    except:
                        pass

                    locator.first.click(timeout=2000)

                    print("✓ Progressive scroll succeeded")
                    return True

                current_top = listbox.evaluate(
                    "el => el.scrollTop"
                )

                listbox.evaluate(
                    "el => el.scrollTop += 250"
                )

                self.page.wait_for_timeout(150)

                new_top = listbox.evaluate(
                    "el => el.scrollTop"
                )

                if new_top == current_top:
                    break

            return False

        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 4
    # ---------------------------------------------------------

    def _type_search(self, target_text: str) -> bool:

        try:
            inputs = self.page.locator(
                """
                input:not([type='hidden']),
                [role='combobox']
                """
            )

            if inputs.count() == 0:
                return False

            textbox = inputs.last

            textbox.click(timeout=2000)
            textbox.fill(target_text)

            self.page.wait_for_timeout(500)

            locator = self._find_option(target_text)

            if locator.count() > 0:
                locator.first.click(timeout=2000)
            else:
                self.page.keyboard.press("Enter")

            print("✓ Type search succeeded")
            return True

        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 5
    # ---------------------------------------------------------

    def _keyboard_navigation(
        self,
        target_text: str
    ) -> bool:

        try:

            for _ in range(100):

                focused = self.page.locator(":focus")

                if focused.count() > 0:
                    el = focused.first
                    text = (
                        el.inner_text()
                        or el.get_attribute("aria-label")
                        or el.text_content()
                        or ""
                    )

                    # Exact / word-boundary — not substring.
                    # "male" in "female" would wrongly select Female.
                    if self._option_text_matches(text, target_text):
                        self.page.keyboard.press("Enter")

                        print(
                            "✓ Keyboard navigation succeeded"
                        )

                        return True

                self.page.keyboard.press("ArrowDown")
                self.page.wait_for_timeout(100)

            return False

        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 6
    # ---------------------------------------------------------

    def _js_click(self, target_text: str) -> bool:

        try:
            locator = self._find_option(target_text)

            if locator.count() == 0:
                return False

            locator.first.evaluate(
                "el => el.click()"
            )

            print("✓ JS click succeeded")
            return True

        except Exception:
            return False

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    def _option_text_matches(self, text: str, target_text: str) -> bool:
        normalized = " ".join((text or "").split()).lower()
        target = " ".join((target_text or "").split()).lower()
        if not target or not normalized:
            return False
        if normalized == target:
            return True
        return bool(
            re.search(rf"\b{re.escape(target)}\b", normalized)
        )

    def _find_option(self, target_text: str):
        # Exact label match. :has-text is substring and matches
        # Female when searching for Male.
        pattern = re.compile(
            rf"^\s*{re.escape(target_text)}\s*$",
            re.IGNORECASE
        )
        return self.page.locator(
            "[role='option'], option, li[role='option'], "
            "div[role='option']"
        ).filter(has_text=pattern)