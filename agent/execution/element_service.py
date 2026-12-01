import re
import time
from core.element_state_utils import ELEMENT_STATE_JS, ELEMENT_PROPERTIES_JS
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


class ElementService:

    ELEMENT_TYPE_MAPPING = {
        "field": "field",
        "input": "field",
        "textbox": "field",
        "textarea": "field",

        "button": "button",
        "link": "link",

        "dropdown": "dropdown",
        "select": "dropdown",
        "combobox": "dropdown",

        "checkbox": "checkbox",
        "radio": "radio",

        "section": "section",
        "panel": "section",

        "text": "text",
        "message": "text",
        "label": "text",

        "icon": "icon"
    }
    
    def __init__(
        self,
        page,
        observer,
        resolver,
        retry_manager,
        page_synchronizer,
        reporter,
        screenshot_manager,
        table_matcher
    ):
        self.page = page
        self.observer = observer
        self.resolver = resolver
        self.retry_manager = retry_manager
        self.page_synchronizer = page_synchronizer
        self.reporter = reporter
        self.screenshot_manager = screenshot_manager
        self.table_matcher = table_matcher

    def set_page(self, page):
        self.page = page
    
    # Describe element
    def describe_element(self, element):
        if not element:
            return "unknown element"
        if isinstance(element, str):
            return element

        text = (
            element.get("directText")
            or element.get("text")
            or element.get("ariaLabel")
            or element.get("label")
            or element.get("placeholder")
            or element.get("alt")
            or element.get("id")
        )
        tag = element.get("tag", "")
        if text and tag:
            return f"{tag} '{text}'"
        return tag or text or "unknown element"

    def return_elements(self,element_type):
        mapping = {
            "clickable": self.observer.get_clickable_elements,
            "input": self.observer.get_input_elements,
            "text": self.observer.get_text_elements,
            "dropdown": self.observer.get_dropdown_options,
            "select": self.observer.get_select_elements,
        }

        getter = mapping.get(element_type)
        return getter() if getter else []

    def find_best_text_match(self, elements, expected_text, context):

        expected_text = expected_text.lower().strip()

        # Exact text match
        for el in elements:
            text = el.get("text", "").lower().strip()
            if text == expected_text:
                return el

        # Partial text match
        for el in elements:
            text = el.get("text", "").lower().strip()
            if expected_text in text:
                return el

        # Fallback to generic resolver
        return self.resolver.find_best_match(elements, expected_text,context,element_type="text")

    def find_element_with_healing(self,target,context,element_type="clickable"):
        max_attempts = self.retry_manager.getMaxRetries()

        for attempt in range(1, max_attempts + 1):
            print("\n" + "=" * 60)
            print(
                f"ELEMENT SEARCH ATTEMPT "
                f"{attempt}/{max_attempts}"
            )
            print("=" * 60)
            if element_type == "select":
                elements = self.observer.get_select_elements()

            elif element_type == "clickable":
                elements = self.observer.get_clickable_elements()

            elif element_type == "input":
                elements = self.observer.get_input_elements()

            elif element_type == "text":
                elements = self.observer.get_text_elements()

            elif element_type == "dropdown":
                elements = self.observer.get_dropdown_options()

            elif element_type == "clickable-OffScreenElements":
                elements = self.observer.get_clickable_elements(includeOffScreen=True)

            else:
                elements = []

            print(
                f"Observed {len(elements)} elements"
            )

            if element_type == "text":
                matched_element = self.find_best_text_match(elements,target,context)
            else:
                matched_element = self.resolver.find_best_match(elements,target,context,element_type=element_type)

            if matched_element:
                print(f"✅ Element found on "f"attempt {attempt}")
                return matched_element
            print("⚠️ Element not found. ""Waiting for page stabilization...")
            self.page_synchronizer.wait_for_dom_stable()

        print("Attempting resolver healing...")
        healed_match = self.resolver.find_best_match_relaxed(elements,target,context,element_type)
        if healed_match:
            print("✅ Resolver healing succeeded")
            return healed_match
        return None

    def is_dropdown_option(self,matched_element):
        is_dropdown_option = False
        if matched_element:
            role = (
                matched_element.get("role", "")
                .lower()
            )

            tag = (
                matched_element.get("tag", "")
                .lower()
            )

            parent_role = (
                matched_element.get("parentRole", "")
                .lower()
            )

            is_dropdown_option = (
                role in ["option", "menuitem"] or
                tag == "option" or
                parent_role in ["listbox", "menu"]
            )
            return is_dropdown_option

    def wait_for_text(self, expected_text,step_name,action,target,value="",context="",optional=False,timeout=30):
        start_time = time.time()
        attempt = 1
        while self.retry_manager.should_retry(attempt):
            try:
                print(f"Waiting for text: {expected_text}")
                # Normalize text
                normalized = (
                    expected_text
                    .replace("-", "[--–—]?")
                    .replace(" ", r"\s*")
                )
                pattern = re.compile(normalized, re.IGNORECASE)
                locator = self.page.get_by_text(pattern).first
                locator.wait_for(
                    state="attached",
                    timeout=timeout*1000
                )
                print(f"✅ Text appeared: {expected_text}")
                duration_ms = round((time.time() - start_time) * 1000)
                screenshot = (self.screenshot_manager.capture(self.page,step_name))
                self.reporter.add_step(step_name,"PASSED",action=action,target=target,actual="Text appeared: "+(target or value or ""), expected = "Wait for the text to appear "+ target or value +" in " + context,screenshot=screenshot,duration_ms=duration_ms)
                break
            except Exception as e:
                print(f"Attempt {attempt} failed")
                attempt+=1
                if(attempt==self.retry_manager.getMaxRetries):
                    print(f"⚠️ Text did not appear: {expected_text}")
                    duration_ms = round((time.time() - start_time) * 1000)
                    screenshot = (self.screenshot_manager.capture(self.page,f"FAILED_{step_name}"))
                    self.reporter.add_step(step_name,"FAILED",error=str(e),action=action,target=target,actual="Text didn't appear: "+(target or value or ""), expected = "Element with text "+ target or value +" in " + context,screenshot=screenshot,duration_ms=duration_ms)
                    if optional:
                        print(f"Optional step failed: {e}")
                    else:
                        raise

    def get_element_text(self, element):
        if not element:
            return ""

        return (
            element.get("text")
            or element.get("directText")
            or element.get("ariaLabel")
            or element.get("label")
            or element.get("placeholder")
            or ""
        )

    def blur(self, locator):
        try:
            locator.evaluate("e => e.blur()")
        except Exception:
            pass

    def press_escape(self):
        self.page.keyboard.press("Escape")

    def fill(self, locator, value):
        element = locator.first.element_handle(timeout=5000)
        if element is None:
            raise Exception("Unable to resolve input element")

        try:
            element.click(force=True)
            element.fill(str(value))
            element.click(force=True)

        except Exception as e:
            raise Exception(
                f"Failed to fill input element: {e}"
            )
 
    def find_table_row(self,table_name,match):
        table = self.observer.get_tables()

        return self.table_matcher.find_matching_row(
            tables=table,
            table_name=table_name,
            match=match
        )
    
    def find_table_action(
        self,
        row,
        action_name
    ):
        """
        Find an action from an already matched table row.

        The row is expected to contain the action metadata extracted
        by UIObserver.get_tables().

        This method does not click the action. It only delegates action
        matching to TableMatcher and returns the matching action metadata.
        """

        print(
            f"Finding table action: {action_name}"
        )

        return self.table_matcher.find_matching_action(
            row,
            action_name
        )
    
    def locate_table_action(
        self,
        table_name,
        expected_values,
        action_name
    ):
        """
        Locate an action inside a specific row of a specific table.

        The method delegates DOM-level locating to UIObserver.

        Parameters:
            table_name:
                Name or semantic identifier of the table.

            expected_values:
                Dictionary containing the values used to identify
                the required row.

                Example:
                {
                    "Mission": "DE20",
                    "User name": "aabokhashabe"
                }

            action_name:
                Name of the action to locate.

                Example:
                "Edit"

        Returns:
            Playwright Locator if the action is found.
            None if the action cannot be located.
        """

        print(
            "Locating table action:"
        )

        print(
            f"  Table: {table_name}"
        )

        print(
            f"  Row values: {expected_values}"
        )

        print(
            f"  Action: {action_name}"
        )

        return self.observer.locate_table_action(
            table_name=table_name,
            expected_values=expected_values,
            action_name=action_name
        )

    def inspect_field_visibility(
        self,
        target,
        context="",
        selector=None
    ):
        """
        Inspect whether a field exists and is displayed.

        This method is independent of the existing observer,
        resolver and locator-healing mechanisms.

        It includes hidden DOM elements.

        Returns:
            {
                "status": "FOUND" | "NOT_FOUND" | "AMBIGUOUS",
                "count": int,
                "visible_count": int,
                "matches": list
            }
        """
        # ------------------------------------------------------
        # Explicit selector
        # ------------------------------------------------------
        if selector:
            locator = self.page.locator(selector)
            count = locator.count()
            matches = []
            for index in range(count):
                current = locator.nth(index)
                visible = current.is_visible()
                matches.append({
                    "index": index,
                    "visible": visible
                })

            return {
                "status": "FOUND" if count else "NOT_FOUND",
                "count": count,
                "visible_count": sum(
                    1 for match in matches
                    if match["visible"]
                ),
                "matches": matches
            }

        # ------------------------------------------------------
        # DOM-based field identification
        # ------------------------------------------------------
        result = self.page.evaluate(
            r"""
            ({ target, context }) => {

                const normalize = value =>
                    String(value || "")
                        .replace(/\s+/g, " ")
                        .trim()
                        .toLowerCase();

                const expected = normalize(target);
                const expectedContext = normalize(context);

                const fieldSelector = [
                    "input",
                    "textarea",
                    "select",
                    "[role='textbox']",
                    "[role='combobox']",
                    "[role='spinbutton']"
                ].join(",");

                const fields = Array.from(
                    document.querySelectorAll(fieldSelector)
                );

                // ------------------------------------------
                // Resolve field names
                // ------------------------------------------
                function getFieldNames(element) {
                    const names = new Set();
                    function add(value) {
                        const name = normalize(value);
                        if (name) {
                            names.add(name);
                        }
                    }

                    add(element.getAttribute("aria-label"));
                    add(element.getAttribute("placeholder"));
                    add(element.getAttribute("name"));
                    add(element.getAttribute("id"));

                    // Associated labels
                    if (element.labels) {
                        Array.from(element.labels).forEach(
                            label => add(label.textContent)
                        );
                    }

                    // aria-labelledby
                    const labelledBy =
                        element.getAttribute("aria-labelledby");

                    if (labelledBy) {
                        labelledBy.split(/\s+/).forEach(id => {
                            const label =
                                document.getElementById(id);
                            if (label) {
                                add(label.textContent);
                            }
                        });
                    }

                    // Parent label
                    const parentLabel =
                        element.closest("label");

                    if (parentLabel) {
                        add(parentLabel.textContent);
                    }

                    // Common field wrapper
                    const wrapper = element.closest(
                        ".form-control, .form-group, " +
                        ".field, .input-group"
                    );

                    if (wrapper) {
                        const labels =
                            wrapper.querySelectorAll("label");
                        labels.forEach(label => {
                            add(label.textContent);
                        });
                    }

                    return Array.from(names);
                }

                // ------------------------------------------
                // Context matching
                // ------------------------------------------
                function matchesContext(element) {
                    if (!expectedContext) {
                        return true;
                    }

                    let current = element.parentElement;
                    while (current) {
                        const headings =
                            current.querySelectorAll(
                                "h1,h2,h3,h4,h5,h6,legend"
                            );
                        for (const heading of headings) {
                            if (
                                normalize(heading.textContent) ===
                                expectedContext
                            ) {
                                return true;
                            }
                        }
                        current = current.parentElement;
                    }
                    return false;
                }

                // ------------------------------------------
                // Visibility
                // ------------------------------------------
                function isDisplayed(element) {
                    let current = element;
                    while (current) {
                        const style =
                            window.getComputedStyle(current);

                        if (
                            style.display === "none" ||
                            style.visibility === "hidden" ||
                            style.visibility === "collapse" ||
                            style.contentVisibility === "hidden" ||
                            current.hasAttribute("hidden")
                        ) {
                            return false;
                        }

                        current = current.parentElement;
                    }

                    const rect =
                        element.getBoundingClientRect();

                    return (
                        rect.width > 0 &&
                        rect.height > 0 &&
                        element.getClientRects().length > 0
                    );
                }

                // ------------------------------------------
                // Identify matching fields
                // ------------------------------------------
                const matches = [];
                for (const element of fields) {
                    const names = getFieldNames(element);
                    if (!names.includes(expected)) {
                        continue;
                    }
                    if (!matchesContext(element)) {
                        continue;
                    }
                    matches.push({
                        tag: element.tagName.toLowerCase(),
                        id: element.id || "",
                        name: element.getAttribute("name") || "",
                        labels: names,
                        visible: isDisplayed(element)
                    });
                }

                return {
                    count: matches.length,
                    visible_count: matches.filter(
                        match => match.visible
                    ).length,
                    matches
                };
            }
            """,
            {
                "target": target,
                "context": context
            }
        )

        # ------------------------------------------------------
        # Determine identification status
        # ------------------------------------------------------
        count = result["count"]
        if count == 0:
            status = "NOT_FOUND"
        elif count > 1 and not context:
            status = "AMBIGUOUS"
        else:
            status = "FOUND"

        return {
            "status": status,
            "count": count,
            "visible_count": result["visible_count"],
            "matches": result["matches"]
        }

    def inspect_element_state(
        self,
        target,
        context="",
        selector=None,
        element_type="",
        wait_for_network=True,
        network_timeout=10000
    ):
        """
        Inspect element existence, visibility,
        disabled state and read-only state.

        Searches:
            - Main document
            - Child iframes
            - Nested iframes
            - Open shadow roots

        Does not invoke locator healing or
        perform UI interactions.
        """

        # ------------------------------------------
        # Normalize and validate element type
        # ------------------------------------------

        element_type = (
            element_type or ""
        ).strip().lower()

        element_type = self.ELEMENT_TYPE_MAPPING.get(
            element_type,
            element_type
        )

        supported_types = {
            "field",
            "button",
            "link",
            "dropdown",
            "checkbox",
            "radio",
            "section",
            "text",
            "icon"
        }

        if (
            element_type
            and element_type not in supported_types
        ):

            raise ValueError(
                f"Unsupported element type: "
                f"'{element_type}'"
            )

        if not selector and not (target or "").strip():

            raise ValueError(
                "Element verification requires a target "
                "or an explicit selector"
            )

        # ------------------------------------------
        # Wait for network stabilization
        # ------------------------------------------

        network_stable = None

        if wait_for_network:

            network_stable = self.wait_for_network_stability(
                timeout=network_timeout
            )

        # ------------------------------------------
        # Initialize aggregated inspection state
        # ------------------------------------------

        all_matches = []
        inspected_frames = []
        frame_errors = []

        context_found = not bool(context)

        # Explicit selectors remain authoritative.
        if selector:
            context_found = True

        frames = list(self.page.frames)

        # ------------------------------------------
        # Inspect every frame
        # ------------------------------------------

        for frame_index, frame in enumerate(frames):

            frame_info = {
                "index": frame_index,
                "name": frame.name,
                "url": frame.url,
                "is_main_frame": (
                    frame == self.page.main_frame
                )
            }

            try:

                if frame.is_detached():

                    raise RuntimeError(
                        "Frame detached before inspection"
                    )

                result = self._inspect_element_in_frame(
                    frame=frame,
                    target=target,
                    context=context,
                    selector=selector,
                    element_type=element_type
                )

                status = result["status"]

                inspected_frames.append({
                    **frame_info,
                    "status": status,
                    "count": result["count"]
                })

                # ----------------------------------
                # Context not present in this frame
                # ----------------------------------

                if status == "CONTEXT_NOT_FOUND":
                    continue

                if status not in {
                    "FOUND",
                    "NOT_FOUND"
                }:

                    raise RuntimeError(
                        f"Unexpected frame inspection "
                        f"status: {status}"
                    )

                context_found = True

                # ----------------------------------
                # Check parent iframe visibility
                # ----------------------------------

                frame_visible = (
                    self._is_frame_displayed(frame)
                    if result["matches"]
                    else True
                )

                frame_inactive = (
                    self._is_frame_inactive(frame)
                    if result["matches"]
                    else False
                )

                # ----------------------------------
                # Aggregate matching elements
                # ----------------------------------

                for match in result["matches"]:

                    all_matches.append({
                        **match,

                        "visible": (
                            match["visible"]
                            and frame_visible
                        ),

                        "inactive": (
                            match.get("inactive", False)
                            or frame_inactive
                        ),

                        "frame_visible": frame_visible,

                        "frame_inactive": frame_inactive,

                        "frame_index": frame_index,

                        "frame_name": frame.name,

                        "frame_url": frame.url
                    })

            except Exception as ex:

                frame_errors.append({
                    **frame_info,
                    "error": str(ex)
                })

        # ------------------------------------------
        # Separate active and inactive matches
        # ------------------------------------------

        active_matches, inactive_matches = (
            self._partition_element_matches(
                all_matches
            )
        )

        # ------------------------------------------
        # Calculate aggregated result
        # ------------------------------------------

        count = len(active_matches)

        visible_count = sum(
            1 for match in active_matches
            if match["visible"]
        )

        inactive_count = len(inactive_matches)

        total_count = len(all_matches)

        # ------------------------------------------
        # Incomplete inspection
        # ------------------------------------------
        if frame_errors:
            status = "INSPECTION_INCOMPLETE"
        elif not context_found:
            status = "CONTEXT_NOT_FOUND"
        elif count:
            status = "FOUND"
        elif inactive_count:
            status = "INACTIVE_ONLY"
        else:
            status = "NOT_FOUND"

        return {
            "status": status,
            "network_stable": network_stable,
            "count": count,
            "visible_count": visible_count,
            "total_count": total_count,
            "inactive_count": inactive_count,
            "matches": active_matches,
            "inactive_matches": inactive_matches,
            "inspected_frames": inspected_frames,
            "frame_errors": frame_errors
        }

    def _is_frame_displayed(self, frame):
        """
        Verify that the frame and all its parent
        iframe elements are displayed.
        """

        current = frame

        while current.parent_frame is not None:

            frame_element = current.frame_element()

            try:

                if not frame_element.is_visible():
                    return False

            finally:

                frame_element.dispose()

            current = current.parent_frame

        return True

    def _is_frame_inactive(self, frame):
        """
        Check whether the iframe or any parent iframe
        belongs to an inactive UI container.
        """

        current = frame

        while current.parent_frame is not None:

            frame_element = current.frame_element()

            try:

                state = frame_element.evaluate(
                    ELEMENT_PROPERTIES_JS
                )

                if state.get("inactive", False):

                    return True

            finally:

                frame_element.dispose()

            current = current.parent_frame

        return False

    def _inspect_element_in_frame(
        self,
        frame,
        target,
        context,
        selector,
        element_type
    ):
        """
        Inspect matching elements within a single frame.

        The JavaScript utility also searches open
        shadow roots inside that frame.
        """

        if selector:

            return self._inspect_selector_in_frame(
                frame,
                selector
            )

        return frame.evaluate(
            ELEMENT_STATE_JS,
            {
                "target": target,
                "context": context,
                "elementType": element_type
            }
        )

    def _inspect_selector_in_frame(
        self,
        frame,
        selector
    ):
        """
        Inspect elements using an explicit Playwright
        selector within a specific frame.
        """

        locator = frame.locator(selector)

        count = locator.count()

        matches = []

        for index in range(count):

            element = locator.nth(index)

            state = element.evaluate(
                ELEMENT_PROPERTIES_JS
            )

            matches.append({
                "index": index,
                "visible": element.is_visible(),
                **state
            })

        return {
            "status": (
                "FOUND" if count else "NOT_FOUND"
            ),
            "count": count,
            "visible_count": sum(
                1 for item in matches
                if item["visible"]
            ),
            "matches": matches
        }

    def _partition_element_matches(self, matches):
        """
        Separate active element matches from elements
        belonging to inactive UI containers.

        Inactive matches are retained for debugging.
        """

        active_matches = []
        inactive_matches = []

        for match in matches:

            if match.get("inactive", False):

                inactive_matches.append(match)

            else:

                active_matches.append(match)

        return active_matches, inactive_matches

    def wait_for_network_stability(
        self,
        timeout=10000
    ):
        """
        Wait until the page reaches network idle state.

        This allows asynchronous API requests to complete
        before inspecting the element state.

        Returns:
            True: Network idle state reached.
            False: Network idle timeout reached.
        """

        print("\nWaiting for network stabilization...")

        try:

            self.page.wait_for_load_state(
                "networkidle",
                timeout=timeout
            )

            print("Network stabilization completed.")

            return True

        except PlaywrightTimeoutError:

            print(
                f"Network stabilization timeout "
                f"after {timeout} ms."
            )

            return False