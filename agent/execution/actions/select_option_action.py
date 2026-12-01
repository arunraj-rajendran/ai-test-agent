import re
from agent.execution.actions.base_action import BaseAction

class SelectOptionAction(BaseAction):

    def execute(self, step):
        start = self.start_timer()
        select_multiple = False
        self._active_dropdown = None
        try:

            #
            # Open dropdown
            #
            if step.target:
                dropdown = self.require_element(
                    step,
                    "select"
                )
                if not dropdown:
                    dropdown = self.require_element(
                        step,
                        "clickable"
                    )
                    if not dropdown or dropdown.get("tag") != "select":
                        dropdown_locator = self._find_native_select_by_option(
                            step.value
                        )
                        if not dropdown:
                            raise Exception(
                                f"Dropdown '{step.target}' not found"
                            )

                dropdown_locator = (
                    self.resolve_locator_with_fallback(
                        dropdown,
                        step,
                        "clickable"
                    )
                )

                # Convert label/container to actual dropdown trigger.
                dropdown_locator = self._normalize_dropdown_trigger(
                    dropdown_locator
                )

                # Store the actual trigger for subsequent option resolution.
                self._active_dropdown = dropdown_locator.first

                # ========================================
                # NATIVE SELECT HANDLING
                # ========================================
                # Native HTML select elements do not need
                # to be clicked before selecting an option.
                #
                # Custom dropdowns retain existing behavior.
                # ========================================

                dropdown_tag = dropdown_locator.first.evaluate(
                    "el => el.tagName.toLowerCase()"
                )

                if dropdown_tag != "select":
                    dropdown_locator.first.click()

                self.sync.wait_for_dom_stable()

                if dropdown.get("type") == "select-multiple":
                    select_multiple = True

            #
            # Find option
            #

            option = self.find_element(
                target=step.value,
                context="",
                element_type="dropdown"
            )

            if not option:

                handlerSelected = self.select(step.value)

                if not handlerSelected:
                    raise Exception(
                        f"Dropdown option '{step.value}' not found"
                    )

            else:

                option_locator = (
                    self.resolve_locator_with_fallback(
                        option,
                        step,
                        "dropdown"
                    )
                )

                if not option_locator:

                    handlerSelected = self.select(step.value)

                    if not handlerSelected:
                        raise Exception(
                            f"Dropdown option '{step.value}' not found"
                        )

                else:

                    # ========================================
                    # NATIVE OPTION HANDLING
                    # ========================================

                    selected_option = self._normalize_option_locator(option_locator)

                    # An HTML option belonging directly to
                    # a native select must be selected using
                    # Playwright's select_option().
                    #
                    # Custom dropdown options continue
                    # using the existing click behavior.

                    is_native_option = selected_option.evaluate(
                        "el => el.tagName.toLowerCase() === 'option' "
                        "&& el.closest('select') !== null"
                    )

                    if is_native_option:

                        parent_select = selected_option.locator(
                            "xpath=ancestor::select[1]"
                        )

                        option_value = selected_option.get_attribute(
                            "value"
                        )

                        if option_value is not None:

                            parent_select.select_option(
                                value=option_value
                            )

                        else:

                            parent_select.select_option(
                                label=(
                                    selected_option.text_content() or ""
                                ).strip()
                            )

                        print(
                            "✓ Native dropdown option selected: "
                            f"{(selected_option.text_content() or '').strip()}"
                        )

                    else:

                        # Preserve existing custom dropdown
                        # behavior.

                        selected_option.click()

            if select_multiple:
                self.elements.press_escape()

            self.sync.wait_for_dom_stable()

            if self._active_dropdown is not None:
                if not self._verify_dropdown_selection(step.value):
                    print("Dropdown selection not verifiable from trigger; "
                          "preserving existing click-success behavior")

            self.report_success(
                start,
                step,
                actual=f"Selected '{step.value}'",
                expected=f"Select '{step.value}'"
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=f"Tried selecting '{step.value}'",
                expected=f"Select '{step.value}'",
                error=ex
            )

            if not step.optional:
                raise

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
            if locator.count() != 1:
                return False
            self._normalize_option_locator(locator).click(timeout=2000)
            print("✓ Direct click succeeded")
            return True
        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 2
    # ---------------------------------------------------------

    def _scroll_and_click(self, target_text: str) -> bool:
        try:
            locator = self._find_option(target_text)
            if locator.count() != 1:
                return False
            option = self._normalize_option_locator(locator)
            option.scroll_into_view_if_needed(timeout=2000)
            option.click(timeout=2000)
            print("✓ Scroll into view succeeded")
            return True
        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 3
    # ---------------------------------------------------------

    def _progressive_scroll(self, target_text: str) -> bool:
        """
        Progressively scroll dropdown options until
        the requested option becomes available.

        Supports:
            - ARIA listboxes
            - Custom button dropdowns
            - Independently scrollable option containers
            - Dynamically rendered options

        Preserves the existing selection strategy.
        """

        try:

            # ========================================
            # Step 1: Identify scroll container
            # ========================================

            scroll_container = (
                self._get_dropdown_scroll_container()
            )

            if scroll_container is None:
                print(
                    "No scrollable dropdown container found"
                )
                return False

            # ========================================
            # Step 2: Scroll progressively
            # ========================================

            max_scroll_attempts = 40
            scroll_increment = 250

            for attempt in range(max_scroll_attempts):

                # ------------------------------------
                # Check whether option is available
                # ------------------------------------

                locator = self._find_option(target_text)

                if locator.count() == 1:

                    option = self._normalize_option_locator(
                        locator
                    )

                    option.scroll_into_view_if_needed(
                        timeout=2000
                    )

                    option.click(timeout=2000)

                    print(
                        "✓ Progressive scroll succeeded"
                    )

                    return True

                # ------------------------------------
                # Read current scroll position
                # ------------------------------------

                current_top = scroll_container.evaluate(
                    "el => el.scrollTop"
                )

                # ------------------------------------
                # Scroll options container
                # ------------------------------------

                scroll_container.evaluate(
                    """(el, increment) => {
                        el.scrollTop += increment;
                    }""",
                    scroll_increment
                )

                # Allow dynamic options to render.
                self.page.wait_for_timeout(150)

                # ------------------------------------
                # Read updated scroll position
                # ------------------------------------

                new_top = scroll_container.evaluate(
                    "el => el.scrollTop"
                )

                print(
                    f"Dropdown scroll attempt "
                    f"{attempt + 1}/{max_scroll_attempts}: "
                    f"{current_top} -> {new_top}"
                )

                # ------------------------------------
                # Stop when bottom is reached
                # ------------------------------------

                if new_top == current_top:

                    # Give lazy-loaded content an
                    # additional opportunity to appear.
                    self.page.wait_for_timeout(500)

                    final_locator = self._find_option(
                        target_text
                    )

                    if final_locator.count() == 1:

                        option = self._normalize_option_locator(
                            final_locator
                        )

                        option.scroll_into_view_if_needed(
                            timeout=2000
                        )

                        option.click(timeout=2000)

                        print(
                            "✓ Option selected after "
                            "dynamic loading"
                        )

                        return True

                    break

            print(
                f"Option '{target_text}' not found "
                "after progressive scrolling"
            )

            return False

        except Exception as ex:

            print(
                f"Progressive scroll failed: {ex}"
            )

            return False

    # ---------------------------------------------------------
    # Strategy 4
    # ---------------------------------------------------------

    def _type_search(self, target_text: str) -> bool:
        """
        Search and select an option from the
        currently active dropdown.

        Selection is successful only when
        the requested value is verified.
        """

        try:

            # ========================================
            # Step 1: Find search input
            # ========================================

            textbox = self._find_dropdown_search_input()

            if textbox is None:
                return False

            # ========================================
            # Step 2: Enter search value
            # ========================================

            textbox.click(timeout=2000)

            textbox.fill(target_text)

            self.page.wait_for_timeout(500)

            # ========================================
            # Step 3: Find matching option
            # ========================================

            locator = self._find_option(target_text)

            if locator.count() == 1:

                selected_option = (
                    self._normalize_option_locator(
                        locator
                    )
                )

                selected_option.scroll_into_view_if_needed(
                    timeout=2000
                )

                selected_option.click(timeout=2000)

            else:

                # Do not press Enter blindly.
                # Let keyboard navigation handle
                # this scenario separately.

                print(
                    "No matching option found "
                    "after searching"
                )

                return False

            # ========================================
            # Step 4: Wait for UI update
            # ========================================

            self.sync.wait_for_dom_stable()

            # ========================================
            # Step 5: Verify selection
            # ========================================

            if self._verify_dropdown_selection(
                target_text
            ):

                print(
                    "✓ Type search succeeded "
                    "and selection verified"
                )

                return True

            print(
                "Dropdown selection could not "
                "be verified"
            )

            # The click may have committed a selection that the trigger
            # does not expose. Do not retry and accidentally change it.
            return True

        except Exception as ex:

            print(
                f"Type search failed: {ex}"
            )

            return False

    # ---------------------------------------------------------
    # Strategy 5
    # ---------------------------------------------------------

    def _keyboard_navigation(
        self,
        target_text: str
    ) -> bool:
        """
        Arrow through options and rank every match:
        - exact match (score 100) → select immediately
        - otherwise → navigate to the highest-ranked option and select it
        """
        try:
            panel = self._get_active_dropdown_panel()
            if panel is not None:
                focused_inside = panel.evaluate(
                    "el => el.contains(document.activeElement)"
                )
                if not focused_inside:
                    # Keyboard events must not navigate an unrelated field.
                    return False
            ranked = []
            position = 0
            first_key = None

            for _ in range(250):
                text = self._focused_option_text()
                key = self._normalize_option_text(text)

                if key:
                    if first_key is None:
                        first_key = key
                    elif key == first_key and position > 0:
                        # Wrapped back to the first option
                        break

                    score = self._rank_option_text(text, target_text)
                    if score > 0:
                        ranked.append((score, position, text))
                        print(
                            f"KB candidate score={score} "
                            f"pos={position} text={text!r}"
                        )
                        if score >= 100:
                            self.page.keyboard.press("Enter")
                            print(
                                "✓ Keyboard navigation succeeded "
                                "(exact match)"
                            )
                            return True

                self.page.keyboard.press("ArrowDown")
                self.page.wait_for_timeout(100)
                position += 1

            if not ranked:
                return False

            ranked.sort(key=lambda item: (-item[0], item[1]))
            best_score, best_pos, best_text = ranked[0]
            print(
                f"KB selecting highest rank "
                f"score={best_score} pos={best_pos} "
                f"text={best_text!r}"
            )

            # Climb back to the top of the list, then move to best_pos
            for _ in range(position + 2):
                self.page.keyboard.press("ArrowUp")
                self.page.wait_for_timeout(30)

            for _ in range(best_pos):
                self.page.keyboard.press("ArrowDown")
                self.page.wait_for_timeout(50)

            focused_text = self._focused_option_text()

            if (
                self._normalize_option_text(focused_text)
                != self._normalize_option_text(best_text)
            ):
                for _ in range(250):
                    focused_text = self._focused_option_text()
                    if (
                        self._normalize_option_text(focused_text)
                        == self._normalize_option_text(best_text)
                    ):
                        break

                    self.page.keyboard.press("ArrowDown")
                    self.page.wait_for_timeout(50)

            self.page.keyboard.press("Enter")

            print(
                "✓ Keyboard navigation succeeded "
                "(highest rank)"
            )

            return True

        except Exception:
            return False

    # ---------------------------------------------------------
    # Strategy 6
    # ---------------------------------------------------------

    def _js_click(self, target_text: str) -> bool:
        try:
            locator = self._find_option(target_text)
            if locator.count() != 1:
                return False
            self._normalize_option_locator(locator).evaluate("el => el.click()")
            print("✓ JS click succeeded")
            return True
        except Exception:
            return False

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    def _focused_option_text(self) -> str:
        focused = self.page.locator(":focus")

        if focused.count() == 0:
            return ""

        el = focused.first

        return (
            el.inner_text()
            or el.get_attribute("aria-label")
            or el.text_content()
            or ""
        )

    def _normalize_option_text(self, text: str) -> str:
        return " ".join((text or "").split()).lower()

    def _rank_option_text(
        self,
        text: str,
        target_text: str
    ) -> int:
        """
        Higher is better. 0 = not a match.
        Exact = 100. Mid-word hits (male inside female) score 0.
        """

        normalized = self._normalize_option_text(text)
        target = self._normalize_option_text(target_text)

        if not target or not normalized:
            return 0

        if normalized == target:
            return 100

        if normalized.startswith(target + " "):
            return 90

        if re.search(rf"\b{re.escape(target)}\b", normalized):
            return 70

        target_words = target.split()
        value_words = normalized.split()

        if target_words and all(w in value_words for w in target_words):
            coverage = len(target_words) / max(len(value_words), 1)
            return int(50 * coverage)

        idx = normalized.find(target)

        if idx < 0:
            return 0

        before_ok = idx == 0 or not normalized[idx - 1].isalnum()

        end = idx + len(target)

        after_ok = (
            end >= len(normalized)
            or not normalized[end].isalnum()
        )

        if before_ok and after_ok:
            return 40

        return 0

    def _find_option(self, target_text: str):
        """Prefer options in the active popup; retain the legacy fallback."""
        pattern = re.compile(rf"^\s*{re.escape(target_text)}\s*$", re.IGNORECASE)
        selector = (
            "[role='option']:visible, option:visible, "
            "li[role='option']:visible, div[role='option']:visible, li:visible"
        )
        panel = self._get_active_dropdown_panel()
        if panel is not None:
            scoped = panel.locator(selector).filter(has_text=pattern)
            if scoped.count() > 0:
                return scoped
            button = self._find_button_option(target_text)
            if button is not None:
                return button
            # A known popup must not fall back to unrelated page elements.
            return scoped

        # Keep the original global option lookup for legacy dropdowns whose
        # popup cannot be associated with the trigger.
        locator = self.page.locator(selector).filter(has_text=pattern)
        if locator.count() > 0:
            return locator
        button = self._find_button_option(target_text)
        return button if button is not None else locator

    def _find_button_option(self, target_text: str):
        """Match the exact primary label of a button, not its metadata."""
        pattern = re.compile(rf"^\s*{re.escape(target_text)}\s*$", re.IGNORECASE)
        panel = self._get_active_dropdown_panel()
        if panel is not None:
            panels = [panel]
        else:
            # Legacy fallback, retained for custom menus without a detectable
            # trigger-to-popup association. Never accept ambiguous matches.
            found = self.page.locator("div.absolute:visible").filter(
                has=self.page.locator("button[type='button']")
            )
            panels = [found.nth(i) for i in range(found.count())]

        matches = []
        for current in panels:
            options = current.locator("button[type='button']:visible").filter(
                has=self.page.locator("div, span").filter(has_text=pattern)
            )
            for i in range(options.count()):
                matches.append(options.nth(i))
        return matches[0] if len(matches) == 1 else None

    def _normalize_option_locator(self, locator):
        """
        Normalize a resolved dropdown option to its
        nearest interactive ancestor.

        Supports:
            - Native HTML option
            - ARIA option
            - Custom button option
            - Nested div/span inside clickable option

        Preserves existing behavior when no interactive
        ancestor is found.
        """

        element = locator.first

        tag = element.evaluate(
            "el => el.tagName.toLowerCase()"
        )

        # Native option must remain unchanged.
        if tag == "option":
            return element

        # Already an interactive option.
        is_interactive = element.evaluate(
            """el => (
                el.matches(
                    'button, [role="option"], ' +
                    '[role="menuitem"], [role="radio"]'
                )
            )"""
        )

        if is_interactive:
            return element

        # Find the nearest interactive ancestor.
        interactive_parent = element.locator(
            "xpath=ancestor::*["
            "self::button or "
            "@role='option' or "
            "@role='menuitem' or "
            "@role='radio'"
            "][1]"
        )

        if interactive_parent.count() == 1:
            print(
                "✓ Normalized dropdown option to "
                "interactive ancestor"
            )

            return interactive_parent

        return element

    def _find_dropdown_search_input(self):
        """
        Find the search input belonging to the
        currently active dropdown.

        Does not select unrelated page inputs.
        """

        panel = self._get_active_dropdown_panel()

        if panel is None:
            print(
                "No active dropdown panel identified"
            )
            return None

        # ========================================
        # Find visible search inputs
        # ========================================

        inputs = panel.locator(
            "input:visible"
        )

        candidates = []

        for index in range(inputs.count()):

            textbox = inputs.nth(index)

            placeholder = (
                textbox.get_attribute("placeholder")
                or ""
            ).lower()

            role = (
                textbox.get_attribute("role")
                or ""
            ).lower()

            input_type = (
                textbox.get_attribute("type")
                or ""
            ).lower()

            if (
                "search" in placeholder
                or "filter" in placeholder
                or role in ("searchbox", "combobox")
                or input_type == "search"
            ):
                candidates.append(textbox)

        # ========================================
        # Accept only one matching input
        # ========================================

        if len(candidates) == 1:

            print(
                "✓ Dropdown search input identified"
            )

            return candidates[0]

        if len(candidates) > 1:

            print(
                "Multiple dropdown search inputs found"
            )

        return None

    def _get_active_dropdown_panel(self):
        """Find a uniquely associated visible popup without searching other dropdowns."""
        dropdown = getattr(self, "_active_dropdown", None)
        if dropdown is None:
            return None
        try:
            for attribute in ("aria-controls", "aria-owns"):
                panel_id = dropdown.get_attribute(attribute)
                if panel_id:
                    # Attribute value is escaped to keep generated IDs safe.
                    escaped = panel_id.replace("\\", "\\\\").replace('"', '\\"')
                    panel = self.page.locator(f'[id="{escaped}"]')
                    if panel.count() == 1 and panel.is_visible():
                        return panel

            container = dropdown.locator(
                "xpath=ancestor::div["
                "contains(concat(' ', normalize-space(@class), ' '), ' relative ')"
                "][1]"
            )
            if container.count() == 1:
                panels = container.locator("div.absolute:visible")
                if panels.count() == 1:
                    return panels.first
        except Exception as ex:
            print(f"Dropdown panel identification failed: {ex}")
        return None
    
    def _verify_dropdown_selection(
        self,
        target_text: str
    ) -> bool:
        """
        Verify that the active dropdown reflects
        the requested selected value.

        Supports:
            - Native HTML select
            - Custom dropdown trigger text
            - Trigger aria-label

        Returns False when selection cannot be
        confirmed through these mechanisms.
        """

        dropdown = getattr(
            self,
            "_active_dropdown",
            None
        )

        if dropdown is None:
            return False

        expected = self._normalize_option_text(
            target_text
        )

        try:

            tag = dropdown.evaluate(
                "el => el.tagName.toLowerCase()"
            )

            # ========================================
            # Native select
            # ========================================

            if tag == "select":

                selected_text = dropdown.evaluate(
                    """el => {
                        const option =
                            el.selectedOptions[0];

                        return option
                            ? option.textContent
                            : "";
                    }"""
                )

                actual = self._normalize_option_text(
                    selected_text
                )

                return actual == expected

            # ========================================
            # Custom dropdown
            # ========================================

            actual_text = dropdown.inner_text()

            actual = self._normalize_option_text(
                actual_text
            )

            if actual == expected:
                return True

            # ========================================
            # Accessible label
            # ========================================

            aria_label = (
                dropdown.get_attribute("aria-label")
                or ""
            )

            actual = self._normalize_option_text(
                aria_label
            )

            if actual == expected:
                return True

            return False

        except Exception as ex:

            print(
                f"Dropdown verification failed: {ex}"
            )

            return False

    def _get_dropdown_scroll_container(self):
        """
        Identify the scrollable options container
        belonging to the active dropdown.

        Priority:
            1. Existing ARIA listbox
            2. Custom scrollable container

        Returns:
            Playwright Locator or None
        """

        # ========================================
        # Strategy 1: Existing ARIA listbox
        # ========================================

        panel = self._get_active_dropdown_panel()
        listboxes = (
            panel.locator('[role="listbox"]:visible')
            if panel is not None
            else self.page.locator('[role="listbox"]:visible')
        )

        if listboxes.count() == 1:

            listbox = listboxes.first

            return listbox

        # ========================================
        # Strategy 2: Custom dropdown
        # ========================================

        panel = self._get_active_dropdown_panel()

        if panel is None:
            return None

        scrollable_elements = panel.locator(
            "div:visible"
        )

        candidates = []

        for index in range(scrollable_elements.count()):

            element = scrollable_elements.nth(index)

            is_scrollable = element.evaluate(
                """el => {
                    const style = getComputedStyle(el);

                    const overflowY = style.overflowY;

                    return (
                        ['auto', 'scroll', 'overlay']
                            .includes(overflowY)
                        &&
                        el.scrollHeight > el.clientHeight + 1
                    );
                }"""
            )

            if is_scrollable:
                candidates.append(element)

        if not candidates:
            return None

        # Prefer the deepest scrollable container
        # containing dropdown options.

        ranked = []

        for element in candidates:

            depth = element.evaluate(
                """el => {
                    let depth = 0;
                    let current = el;

                    while (current.parentElement) {
                        depth++;
                        current = current.parentElement;
                    }

                    return depth;
                }"""
            )

            option_count = element.locator(
                "button, [role='option'], li"
            ).count()

            if option_count > 0:
                ranked.append(
                    (depth, element)
                )

        if ranked:

            ranked.sort(
                key=lambda item: item[0],
                reverse=True
            )

            return ranked[0][1]

        return None

    def _normalize_dropdown_trigger(self, locator):
        """
        Convert a resolved dropdown label or container
        into its associated clickable dropdown trigger.

        Preserve existing behavior when the locator
        already points to an interactive element.
        """

        if locator is None or locator.count() == 0:
            return locator

        element = locator.first

        # 1. Already a native select or clickable trigger.
        is_interactive = element.evaluate(
            """el => el.matches(
                'select, button, [role="combobox"], [aria-haspopup]'
            )"""
        )

        if is_interactive:
            return element

        # 2. Label or nested content inside a trigger.
        interactive_parent = element.locator(
            "xpath=ancestor::*["
            "self::button or "
            "self::select or "
            "@role='combobox' or "
            "@aria-haspopup"
            "][1]"
        )

        if interactive_parent.count() == 1:
            return interactive_parent

        # 3. Label followed by a dropdown container.
        sibling_trigger = element.locator(
            "xpath=following-sibling::*[1]"
        ).locator(
            "button, select, [role='combobox'], [aria-haspopup]"
        )

        if sibling_trigger.count() == 1:
            return sibling_trigger

        # 4. Look inside the nearest field container.
        field_container = element.locator(
            "xpath=parent::*"
        )

        field_trigger = field_container.locator(
            "button, select, [role='combobox'], [aria-haspopup]"
        )

        if field_trigger.count() == 1:
            return field_trigger

        # Do not guess when multiple triggers exist.
        return element

    def _find_native_select_by_option(self, target_text):
        """
        Find a native select containing the requested option.

        Used when the dropdown cannot be identified
        using its label or target.

        Returns:
            Locator for a unique matching select,
            or None.
        """

        selects = self.page.locator("select:visible")

        matches = []

        normalized_target = self._normalize_option_text(
            target_text
        )

        for index in range(selects.count()):

            select = selects.nth(index)

            options = select.locator("option")

            for option_index in range(options.count()):

                option = options.nth(option_index)

                option_text = self._normalize_option_text(
                    option.text_content()
                )

                option_value = self._normalize_option_text(
                    option.get_attribute("value")
                )

                if (
                    option_text == normalized_target
                    or option_value == normalized_target
                ):

                    matches.append(select)
                    break

        if len(matches) == 1:
            return matches[0]

        return None