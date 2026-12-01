from pickle import TRUE
import re
from core.retry_manager import RetryManager
from agent.locator.locator_builder import LocatorBuilder
from agent.synchronization.page_synchronizer import PageSynchronizer
from core.observer import UIObserver

class LocatorService:
    
    def __init__(
        self,
        page,
        retry_manager,
        locator_builder,
        page_synchronizer
    ):
        self.page = page
        self.retry_manager = RetryManager()
        self.locator_builder = locator_builder
        self.page_synchronizer = page_synchronizer
        self.observer = UIObserver(self.page)
    
    def get_locator(self, element):
        return self.resolve_locator_with_healing(element)

    def get_clickable_input_for_span(self,span_locator):
        try:
            # Find the nearest dev-collapse parent
            collapse = span_locator.locator(
                "xpath=ancestor::div[contains(@class, 'collapse')]"
            )

            if collapse.count() > 0:
                # Look for checkbox inside this collapse
                checkbox = collapse.locator(
                    ":scope > input[type='checkbox']"
                ).first
                
                if checkbox.count() > 0:
                    checkbox_id = checkbox.get_attribute("id")
                    checkbox_name = checkbox.get_attribute("name")

                    if checkbox_id:
                        return f"input#{checkbox_id}"

                    elif checkbox_name:
                        return f"input[type='checkbox'][name='{checkbox_name}']"

                    else:
                        return checkbox
                    
        except Exception:
            pass

    def resolve_locator(self, element):
        candidates = self.get_locator_candidates(element)
        print("\nLOCATOR CANDIDATES")
        print("-" * 50)
        for score, description, locator in candidates:
            try:
                count = locator.count()
                print(
                    f"{score} | "
                    f"{description} | "
                    f"matches={count}"
                )
                if count > 0 and count <= 3:
                    print(
                        f"✅ Selected: {description}"
                    )
                    return locator.first
            except Exception:
                continue
        return None

    def resolve_locator_with_healing(self, element):
        candidates = self.get_locator_candidates(element)
        hierarchy_locator_check = True
        max_attempts = self.retry_manager.getMaxRetries()
        target_tag = element.get("tag", "").lower()

        print("-" * 50)
        print("\nLOCATOR CANDIDATES")

        for score, description, locator in candidates:
            print(
                f"\nTrying locator candidate: "
                f"{description} (score={score})"
            )

            for attempt in range(1, max_attempts + 1):
                try:
                    count = locator.count()
                    print(
                        f"Attempt {attempt}/{max_attempts} "
                        f"matches={count}"
                    )

                    """ for i in range(locator.count()):
                        el = locator.nth(i)
                        print(f"\nMATCH {i}")
                        print("Tag:", el.evaluate("(e) => e.tagName"))
                        print("Text:", repr(el.inner_text()))
                        print("HTML:", el.evaluate("(e) => e.outerHTML")) """

                    if count == 0:
                        print("No matches — trying next candidate")
                        break

                    # Strict locator: high-confidence candidate
                    if score >= 50 and count == 1:
                        selected = locator.first

                        # ============================================
                        # NATIVE HTML OPTION HANDLING
                        # ============================================
                        if target_tag == "option":

                            parent_select = selected.locator(
                                "xpath=ancestor::select[1]"
                            )

                            if parent_select.count() == 0:
                                print("❌ Option has no parent select")
                                break

                            if not parent_select.is_enabled():
                                print("❌ Parent select is disabled")
                                break

                            # Check whether the native select is visible
                            if not parent_select.is_visible():
                                print("❌ Parent select is not visible")
                                break

                            # Check whether the native select is topmost
                            is_topmost = self.is_locator_topmost(parent_select)

                            print(
                                f"Native select top-most check: {is_topmost}"
                            )

                            if not is_topmost:
                                print(
                                    "❌ Native select is covered by another element"
                                )
                                break

                            print(
                                f"✅ Returning native dropdown option: "
                                f"{description}"
                            )

                            return selected

                        # Not a native select option.
                        # Continue through the existing visibility checks.

                        # ============================================
                        # NORMAL ELEMENT VISIBILITY CHECK
                        # ============================================
                        if not selected.is_visible():
                            print(
                                "❌ Locator matched one element, "
                                "but element is not visible"
                            )
                            break

                        # ============================================
                        # TOP-MOST CHECK
                        # ============================================
                        is_topmost = self.is_locator_topmost(selected)
                        print(f"Top-most check: {is_topmost}")
                        if is_topmost:
                            print(
                                f"✅ Returning top-most locator: "
                                f"{description}"
                            )
                            return selected

                        # ============================================
                        # EXISTING LI HANDLING
                        # ============================================
                        if target_tag in ("li", "option"):
                            return selected

                        if target_tag == "span":
                            self.scroll_until_usable(selected,element)
                            inputLoctor = self.get_clickable_input_for_span(selected)
                            if inputLoctor:
                                is_topmost = self.is_locator_topmost(inputLoctor)
                                if is_topmost:
                                    print(
                                        f"✅ Returning input locator: "
                                        f"{description}"
                                    )
                                    return inputLoctor

                        if self.scroll_until_usable(selected,element):
                            return selected

                    # Multiple matches: refine or select a usable element
                    elif count > 1:
                        if target_tag == "li" and count < 3:
                            return locator.first

                        # ==========================================================
                        # NATIVE OPTION HANDLING — MULTIPLE MATCHES
                        # ==========================================================
                        if target_tag == "option":
                            valid_option_indexes = []
                            for index in range(count):
                                candidate_locator = locator.nth(index)
                                try:
                                    parent_select = candidate_locator.locator(
                                        "xpath=ancestor::select[1]"
                                    )
                                    if parent_select.count() == 0:
                                        continue
                                    # Ignore disabled native dropdowns
                                    if not parent_select.is_enabled():
                                        print(
                                            f"Option index {index}: "
                                            "Parent select is disabled"
                                        )
                                        continue
                                    # Ignore hidden native dropdowns
                                    if not parent_select.is_visible():
                                        print(
                                            f"Option index {index}: "
                                            "Parent select is not visible"
                                        )
                                        continue
                                    # Check the actual select, not the option
                                    is_topmost = self.is_locator_topmost(
                                        parent_select
                                    )
                                    print(
                                        f"Option index {index}: "
                                        f"Parent select topmost={is_topmost}"
                                    )
                                    if is_topmost:
                                        valid_option_indexes.append(index)
                                except Exception as ex:
                                    print(
                                        f"Native option check failed "
                                        f"for index {index}: {ex}"
                                    )
                            print(
                                f"Valid native option indexes: "
                                f"{valid_option_indexes}"
                            )
                            if len(valid_option_indexes) == 1:
                                selected_index = valid_option_indexes[0]
                                print(
                                    f"✅ Returning native option "
                                    f"at index {selected_index}"
                                )
                                return locator.nth(selected_index)

                        if count<4:
                            # Check topmost status of all matching elements
                            topmost_indexes = []
                            for index in range(count):
                                candidate_locator = locator.nth(index)
                                try:
                                    self.scroll_until_usable(candidate_locator,element)
                                    if self.is_locator_topmost(candidate_locator):
                                        topmost_indexes.append(index)
                                except Exception as ex:
                                    print(
                                        f"Top-most check failed for match "
                                        f"{index}: {ex}"
                                    )
                            print(f"Top-most matching indexes: {topmost_indexes}")
                            # Return only when exactly one element is topmost
                            if len(topmost_indexes) == 1:
                                print(
                                    f"✅ Returning unique top-most match "
                                    f"at index {topmost_indexes[0]}: {description}"
                                )
                                return locator.nth(topmost_indexes[0])

                        if hierarchy_locator_check:
                            hierarchy_locator_check = False
                            locator = self.refine_locator_using_hierarchy(
                                locator,
                                element
                            )

                            if not locator:
                                break 

                        if self.scroll_until_usable(locator,element):
                            return locator

                    else:
                        print(
                            f"Locator count is {count}, "
                            "which is not valid — trying next candidate"
                        )
                        break

                except Exception as ex:
                    print(f"Locator check failed: {ex}")

                self.page_synchronizer.wait_for_dom_stable()

        if hierarchy_locator_check:
            hierarchy_locator_check = False
            locator = self.refine_locator_using_hierarchy(
                locator,
                element
            )

            if locator:
                if self.scroll_until_usable(locator,element):
                    return locator
        
        return None

    def validate_ai_locator(self,locator,element=None):
        try:
            count = locator.count()
            print(f"AI locator matches="f"{count}")
            if count == 0:
                return False
            if count > 10:
                return False
            first = locator.first
            if not first.is_visible():
                return False
            first.bounding_box()
            return True
        except Exception:
            return False

    def get_locator_candidates(self, element):
        candidates = []
        text = element.get("text", "")
        aria = element.get("ariaLabel", "")
        placeholder = element.get("placeholder", "")
        alt = element.get("alt", "")
        role = element.get("role", "")
        tag = element.get("tag", "")
        label_text = (element.get("labelText") or element.get("label") or "")

        # ==========================================================
        # SPECIAL HANDLING : CHECKBOX / RADIO
        # ==========================================================
        if tag == "input" and element.get("type") in ["checkbox", "radio"]:

            input_type = element.get("type")
            table_row_text = element.get("tableRowText") or ""
            table_row_cells = element.get("tableRowCells") or []

            # ======================================================
            # 1. TABLE ROW CHECKBOX / RADIO
            # ======================================================
            if table_row_text:
                # Generate one candidate for each non-empty cell.
                # Each candidate is scoped to a table row containing
                # that cell's exact text.

                for cell_text in table_row_cells:
                    cell_text = str(cell_text).strip()
                    if not cell_text:
                        continue
                    row_locator = self.page.locator("tr").filter(
                        has=self.page.locator("td").get_by_text(
                            cell_text,
                            exact=True
                        )
                    )
                    checkbox_locator = row_locator.locator(
                        f"input[type='{input_type}']"
                    )
                    candidates.append(
                        (
                            320,
                            f"table-row[{cell_text}] >> {input_type}",
                            checkbox_locator
                        )
                    )

            # ======================================================
            # 2. EXISTING LABEL-BASED CHECKBOX / RADIO
            # ======================================================
            elif label_text:
                try:
                    candidates.append(
                        (
                            300,
                            f"label={label_text}",
                            self.page.get_by_label(label_text)
                        )
                    )
                except Exception:
                    pass

                try:
                    candidates.append(
                        (
                            290,
                            f"checkbox-text={label_text}",
                            self.page.locator(
                                f"label:has-text('{label_text}') input"
                            )
                        )
                    )
                except Exception:
                    pass

                try:
                    candidates.append(
                        (
                            280,
                            f"checkbox-role={label_text}",
                            self.page.get_by_text(
                                label_text,
                                exact=False
                            )
                        )
                    )
                except Exception:
                    pass

                try:
                    candidates.append(
                        (
                            295,
                            f"label-parent-checkbox={label_text}",
                            self.page.locator(
                                f"xpath=//label[normalize-space()='{label_text}']/.."
                            ).locator(
                                "input[type='checkbox'], input[type='radio']"
                            )
                        )
                    )
                except Exception:
                    pass

        # ==========================================================
        # HIGH PRIORITY: SELECT
        # Priority: tag+id > tag+label > tag+name
        # ==========================================================
        if tag == "select":
            select_id = (element.get("id") or "").strip()
            select_name = (element.get("name") or "").strip()
            select_label = (
                label_text
                or text
                or ""
            ).strip()

            # 1) tag + id
            if select_id:
                candidates.append(
                    (
                        330,
                        f"select#{select_id}",
                        self.page.locator(f"select#{select_id}")
                    )
                )
                candidates.append(
                    (
                        325,
                        f"select[id={select_id}]",
                        self.page.locator(
                            f"select[id='{select_id}']"
                        )
                    )
                )

            # 2) tag + label text
            if select_label:
                try:
                    candidates.append(
                        (
                            310,
                            f"select-label={select_label}",
                            self.page.get_by_label(select_label)
                        )
                    )
                except Exception:
                    pass
                candidates.append(
                    (
                        300,
                        f"label:has-text={select_label} >> select",
                        self.page.locator(
                            f"label:has-text('{select_label}')"
                        ).locator("xpath=following::select[1]")
                    )
                )
                candidates.append(
                    (
                        295,
                        f"*:near-label={select_label} select",
                        self.page.locator(
                            f"select:near(:text('{select_label}'))"
                        )
                    )
                )

            # 3) tag + name
            if select_name:
                candidates.append(
                    (
                        290,
                        f"select[name={select_name}]",
                        self.page.locator(
                            f"select[name='{select_name}']"
                        )
                    )
                )

        # ==========================================================
        # HIGH PRIORITY: INPUT WITH STABLE IDENTITY
        # Prefer id / name / type over label (label often matches wrong)
        # ==========================================================
        if tag == "input" and element.get("id"):
            el_id = element["id"]
            el_type = element.get("type") or ""
            el_name = element.get("name") or ""
            container_id = element.get("containerId") or ""

            if container_id:
                candidates.append(
                    (
                        260,
                        f"#{container_id} #{el_id}",
                        self.page.locator(
                            f"#{container_id} #{el_id}"
                        )
                    )
                )

            if el_type:
                candidates.append(
                    (
                        250,
                        f"input#{el_id}[type={el_type}]",
                        self.page.locator(
                            f"input#{el_id}[type='{el_type}']"
                        )
                    )
                )

            candidates.append(
                (
                    240,
                    f"input#{el_id}",
                    self.page.locator(f"input#{el_id}")
                )
            )

            if el_name and el_type:
                candidates.append(
                    (
                        235,
                        f"input[name={el_name}][type={el_type}]",
                        self.page.locator(
                            f"input[name='{el_name}']"
                            f"[type='{el_type}']"
                        )
                    )
                )

            if el_name:
                candidates.append(
                    (
                        230,
                        f"input[name={el_name}]",
                        self.page.locator(
                            f"input[name='{el_name}']"
                        )
                    )
                )

        # ==========================================================
        # HIGH PRIORITY: BUTTON / SPAN
        #
        # BUTTON:
        #   Use role/button-specific locators.
        #
        # SPAN:
        #   Use span-specific locators.
        #   IMPORTANT: Do not use button[type=...] or
        #   get_by_role("button") unless the span itself has
        #   role="button".
        #
        # Both support card/section scoping to disambiguate
        # duplicate labels such as:
        #
        #   Add
        #   Add
        #   Add
        #
        # Example:
        #
        # <div class="card">
        #     <div>EXTERNAL IDENTIFIERS</div>
        #     <span>Add</span>
        # </div>
        #
        # Locator:
        #   card[EXTERNAL IDENTIFIERS] >> span=Add
        # ==========================================================

        if tag == "button" or tag == "span":
            raw_button_text = (
                element.get("directText")
                or text
                or element.get("value")
                or ""
            ).strip()
            button_type = (
                element.get("type") or ""
            ).strip().lower()
            button_class = (
                element.get("class") or ""
            ).strip()
            class_tokens = button_class.split()
            aria_label = (
                element.get("ariaLabel")
                or aria
                or ""
            ).strip()

            # ------------------------------------------------------
            # Target tag
            #
            # This is the important difference between button/span.
            # ------------------------------------------------------
            target_tag = "button" if tag == "button" else "span"

            # ------------------------------------------------------
            # Strip decorative prefixes (+, x, icons, etc.)
            # ------------------------------------------------------
            button_text = re.sub(
                r"^[\s\+\u00d7\u2212\u2013\u2014\-•·]+",
                "",
                raw_button_text
            ).strip()
            # Collapse whitespace / newlines
            button_text = re.sub(
                r"\s+",
                " ",
                button_text

            )
            contains_name = None
            flexible_name = None
            if button_text:
                flexible_name = re.compile(
                    rf"^[\s\+\u00d7\u2212\-•·]*\s*"
                    rf"{re.escape(button_text)}\s*$",
                    re.IGNORECASE
                )

                contains_name = re.compile(
                    re.escape(button_text),
                    re.IGNORECASE
                )

            # ======================================================
            # CARD CONTEXT
            # ======================================================

            card_text = (
                element.get("cardText") or ""
            ).strip()

            usable_card_text = (
                bool(card_text)
                and len(card_text) < 50
                and "\n" not in card_text
                and "\r" not in card_text
            )

            card_title = (
                card_text
                if usable_card_text
                else (
                    element.get("cardTitle")
                    or element.get("containerTitle")
                    or ""
                )
            ).strip()

            # Ignore junk titles
            usable_card_title = (
                bool(card_title)
                and len(card_title) >= 3
                and card_title not in {
                    "✕",
                    "×",
                    "x",
                    "X",
                    "+"
                }

                and not re.fullmatch(
                    r"[\W_]+",
                    card_title
                )
            )

            # Generic labels where duplicate occurrences are common
            generic_button_labels = {
                "add",
                "edit",
                "remove",
                "delete",
                "cancel",
                "close",
                "save",
                "ok",
                "yes",
                "no",
                "apply",
                "continue",
                "next",
                "back",
                "submit",
            }

            needs_scope = (
                usable_card_title
                and button_text
                and button_text.lower() in generic_button_labels
            )

            # ======================================================
            # ARIA LABEL
            #
            # Button:
            #     button[aria-label='Add Phone']
            #
            # Span:
            #     span[aria-label='Add Phone']
            #
            # ======================================================

            if aria_label:
                aria_exact = re.compile(
                    rf"^{re.escape(aria_label)}$",
                    re.IGNORECASE
                )

                if "'" in aria_label and '"' not in aria_label:
                    aria_css = (
                        f'{target_tag}[aria-label="{aria_label}"]'
                    )

                else:
                    safe_aria = aria_label.replace(
                        "'",
                        r"\'"
                    )

                    aria_css = (
                        f"{target_tag}"
                        f"[aria-label='{safe_aria}']"
                    )

                candidates.append(
                    (
                        360,
                        f"{target_tag}[aria-label]={aria_label}",
                        self.page.locator(aria_css)
                    )
                )

                # get_by_role("button") is valid for button,
                # or span having role="button".
                if tag == "button" or role == "button":
                    candidates.append(
                        (
                            355,
                            f"button-role-aria={aria_label}",
                            self.page.get_by_role(
                                "button",
                                name=aria_exact
                            )
                        )
                    )

            # ======================================================
            # SCOPE DUPLICATE LABELS BY CARD / SECTION TITLE
            # ======================================================
            if button_text and usable_card_title:
                title_re = re.compile(
                    re.escape(card_title),
                    re.IGNORECASE
                )

                scoped_priority = (
                    350
                    if needs_scope
                    else 240
                )

                # --------------------------------------------------
                # Find card containing the card title
                # --------------------------------------------------

                card = self.page.get_by_text(
                    title_re
                ).locator(
                    "xpath=ancestor::*["
                    "contains("
                    "concat(' ', normalize-space(@class), ' '),"
                    " ' card '"
                    ")"
                    "][1]"
                )

                collapse = self.page.locator(
                    "div.collapse"
                ).filter(
                    has_text=title_re
                )

                # --------------------------------------------------
                # BUTTON
                # --------------------------------------------------

                if tag == "button":
                    card_button = card.get_by_role(
                        "button",
                        name=flexible_name
                    )

                    candidates.append(
                        (
                            scoped_priority + 5,
                            f"card[{card_title}] >> "
                            f"button={button_text}",
                            card_button
                        )
                    )

                    card_button_text = card.locator(
                        "button",
                        has_text=contains_name
                    )

                    candidates.append(
                        (
                            scoped_priority,
                            f"card-text[{card_title}] >> "
                            f"button={button_text}",
                            card_button_text
                        )
                    )

                    print(collapse.count)
                    if collapse.count() > 0:
                        print(collapse.count)
                        collapse_button = collapse.get_by_role(
                            "button",
                            name=flexible_name
                        )

                        candidates.append(
                            (
                                scoped_priority + 4,
                                f"collapse[{card_title}] >> "
                                f"button={button_text}",
                                collapse_button
                            )
                        )

                        collapse_button_text = collapse.locator(
                            "button",
                            has_text=contains_name
                        )

                        candidates.append(
                            (
                                scoped_priority + 1,
                                f"collapse-text[{card_title}] >> "
                                f"button={button_text}",
                                collapse_button_text
                            )
                        )

                    # Type-specific candidate only when type exists
                    if button_type:
                        type_suffix = (
                            f"[type='{button_type}']"
                        )
                        card_typed_button = card.locator(
                            f"button{type_suffix}",
                            has_text=contains_name
                        )

                        candidates.append(
                            (
                                scoped_priority - 2,
                                f"card-type[{card_title}] >> "
                                f"button[type={button_type}]="
                                f"{button_text}",
                                card_typed_button
                            )
                        )

                # --------------------------------------------------
                # SPAN
                #
                # IMPORTANT:
                # Never use get_by_role("button") here.
                #
                # Find the actual span inside the identified card.
                # --------------------------------------------------

                else:
                    card_span = card.locator(
                        "span",
                        has_text=contains_name
                    )

                    candidates.append(

                        (
                            scoped_priority + 5,
                            f"card[{card_title}] >> "
                            f"span={button_text}",
                            card_span
                        )
                    )

                    # Exact-ish text fallback for span
                    card_span_text = card.locator(
                        "span"
                    ).filter(
                        has_text=flexible_name
                    )
                    candidates.append(
                        (
                            scoped_priority,
                            f"card-text[{card_title}] >> "
                            f"span={button_text}",
                            card_span_text
                        )
                    )

                # ==================================================
                # HEADER-BASED SCOPING
                #
                # Works when the title is inside <header>.
                #
                # target_tag is used instead of hardcoded button.
                # ==================================================
                header = self.page.locator(
                    "header, h1, h2, h3, h4, h5, h6, "
                    "[role='heading'], [aria-label]"
                ).filter(
                    has_text=title_re
                )

                target_sel = target_tag

                # --------------------------------------------------
                # header → parent → target
                # --------------------------------------------------
                candidates.append(
                    (
                        scoped_priority,
                        f"header-parent[{card_title}] >> "
                        f"{target_tag}={button_text}",
                        header.locator(
                            "xpath=.."
                        ).locator(
                            target_sel,
                            has_text=contains_name
                        )
                    )
                )

                # Additional candidate using aria-label
                if aria_label:
                    candidates.append(
                        (
                            scoped_priority,
                            f"header-parent[{card_title}] >> "
                            f"{target_tag}[aria-label='{aria_label}']",
                            header.locator(
                                "xpath=.."
                            ).locator(
                                f"{target_sel}[aria-label='{aria_label}']"
                            )
                        )
                    )

                # --------------------------------------------------
                # header → following sibling → target
                # --------------------------------------------------
                candidates.append(

                    (
                        scoped_priority - 2,
                        f"header-sibling[{card_title}] >> "
                        f"{target_tag}={button_text}",
                        header.locator(
                            "xpath=following-sibling::*"
                        ).locator(
                            target_sel,
                            has_text=contains_name
                        )
                    )
                )

                # --------------------------------------------------
                # Ancestor containing title + target
                #
                # BUTTON:
                #   ancestor containing .//button
                #
                # SPAN:
                #   ancestor containing .//span
                # --------------------------------------------------
                safe_btn = (
                    button_text
                    .replace("'", "")
                )

                candidates.append(
                    (
                        scoped_priority - 5,
                        f"panel[{card_title}] >> "
                        f"{target_tag}={button_text}",
                        self.page.get_by_text(
                            title_re
                        ).locator(
                            "xpath=ancestor::*"
                            f"[.//{target_tag}[contains("
                            "normalize-space(.), "
                            f"'{safe_btn}')]][1]"
                        ).locator(
                            target_sel,
                            has_text=contains_name
                        )
                    )
                )

                # --------------------------------------------------
                # Heading scope
                #
                # Only meaningful for actual buttons.
                # A normal span should not be treated as a button.
                # --------------------------------------------------

                if tag == "button":
                    candidates.append(
                        (
                            scoped_priority - 15,
                            f"heading-scope[{card_title}] >> "
                            f"button={button_text}",
                            self.page.get_by_role(
                                "heading",
                                name=title_re
                            ).locator(
                                "xpath=.."
                            ).get_by_role(
                                "button",
                                name=contains_name
                            )
                        )
                    )

            # ======================================================
            # UNSCOPED MATCHES
            # ======================================================

            unscoped_priority = (
                200
                if usable_card_title
                else 320
            )

            # ======================================================
            # BUTTON-SPECIFIC LOCATORS
            # ======================================================

            if tag == "button":
                if button_text and button_type:
                    candidates.append(
                        (
                            unscoped_priority,
                            f"button[type={button_type}]="
                            f"{button_text}",
                            self.page.locator(
                                f"button[type='{button_type}']",
                                has_text=contains_name
                            )
                        )
                    )

                # --------------------------------------------------
                # Distinctive button classes
                # --------------------------------------------------

                for marker in (
                    "btn-ghost",
                    "btn-secondary",
                    "btn-primary",
                    "btn-outline",
                    "btn-error",
                    "btn-warning",
                    "btn-success",
                    "btn-link",
                ):

                    if (
                        marker not in class_tokens
                        or not button_text
                    ):
                        continue
                    marker_priority = (
                        210
                        if usable_card_title
                        else 325
                    )

                    if button_type:
                        candidates.append(
                            (
                                marker_priority,
                                f"button[type={button_type}]."
                                f"{marker}={button_text}",
                                self.page.locator(
                                    f"button[type='{button_type}']."
                                    f"{marker}",
                                    has_text=contains_name
                                )
                            )
                        )

                    candidates.append(
                        (
                            marker_priority - 10,
                            f"button.{marker}={button_text}",
                            self.page.locator(
                                f"button.{marker}",
                                has_text=contains_name
                            )
                        )
                    )

                # --------------------------------------------------
                # Footer reset / dialog chrome
                # --------------------------------------------------

                if (
                    button_type == "reset"
                    and button_text
                ):

                    candidates.append(
                        (
                            330,
                            f"footer button[type=reset]="
                            f"{button_text}",
                            self.page.locator(
                                "footer"
                            ).locator(
                                "button[type='reset']",
                                has_text=contains_name
                            )
                        )
                    )

            # ======================================================
            # SPAN-SPECIFIC LOCATORS
            #
            # Do NOT use button[type] / button.class here.
            # ======================================================

            else:
                if button_text:
                    # Exact-ish span text
                    candidates.append(
                        (
                            unscoped_priority,
                            f"span={button_text}",
                            self.page.locator(
                                "span"
                            ).filter(
                                has_text=flexible_name
                            )
                        )
                    )

                    # Contains text fallback
                    candidates.append(
                        (
                            unscoped_priority - 10,
                            f"span:has-text={button_text}",
                            self.page.locator(
                                "span",
                                has_text=contains_name
                            )
                        )
                    )

                    # Class + span
                    for marker in (
                        "btn-ghost",
                        "btn-secondary",
                        "btn-primary",
                        "btn-outline",
                        "btn-error",
                        "btn-warning",
                        "btn-success",
                        "btn-link",
                    ):
                        if marker not in class_tokens:
                            continue

                        candidates.append(
                            (
                                unscoped_priority - 15,
                                f"span.{marker}={button_text}",
                                self.page.locator(
                                    f"span.{marker}",
                                    has_text=contains_name
                                )
                            )
                        )

            # ======================================================
            # GENERIC ROLE / TEXT MATCHES
            # ======================================================
            if button_text:
                # Only use button role for actual buttons or spans
                # explicitly having role="button".
                if tag == "button" or role == "button":
                    candidates.append(

                        (
                            180,
                            f"button-role~={button_text}",
                            self.page.get_by_role(
                                "button",
                                name=flexible_name
                            )
                        )
                    )

                    candidates.append(
                        (
                            170,
                            f"button-role-contains={button_text}",
                            self.page.get_by_role(
                                "button",
                                name=contains_name
                            )
                        )
                    )

                # --------------------------------------------------
                # Direct target-tag text fallback
                # --------------------------------------------------
                candidates.append(
                    (
                        160,
                        f"{target_tag}:has-text="
                        f"{button_text}",
                        self.page.locator(
                            target_tag,
                            has_text=contains_name
                        )
                    )
                )

                candidates.append(
                    (
                        150,
                        f"{target_tag}.filter-text="
                        f"{button_text}",
                        self.page.locator(
                            target_tag
                        ).filter(
                            has_text=contains_name
                        )
                    )
                )

            # ======================================================
            # BUTTON TYPE=SUBMIT
            #
            # ONLY for actual buttons.
            # ======================================================
            if tag == "button" and button_type == "submit":
                if button_text:
                    candidates.append(

                        (
                            240,
                            f"button[type=submit]={button_text}",
                            self.page.locator(
                                "button[type='submit']",
                                has_text=contains_name
                            )
                        )
                    )
                candidates.append(
                    (
                        220,
                        "button[type=submit]",
                        self.page.locator(
                            "button[type='submit']"
                        )
                    )
                )

        # ==========================================================
        # SPECIAL HANDLING #1 : LABEL -> ASSOCIATED CONTROL
        # ==========================================================
        if tag == "label":
            try:
                label_id = element.get("id")
                if label_id:
                    label_locator = self.page.locator(
                        f"#{label_id}"
                    )
                    for_attr = label_locator.get_attribute("for")
                    if for_attr:
                        candidates.append(
                            (
                                110,
                                f"label-for={for_attr}",
                                self.page.locator(
                                    f"#{for_attr}"
                                )
                            )
                        )
                if text:
                    candidates.append(
                        (
                            105,
                            f"label={text}",
                            self.page.get_by_label(text)
                        )
                    )
            except Exception:
                pass

        # ==========================================================
        # SPECIAL HANDLING #2 : INPUT SUBMIT BUTTON
        # Amazon Continue Button
        # ==========================================================
        if (tag == "input" and element.get("type") == "submit" and text):
            candidates.append(
                (
                    100,
                    f"submit-button={text}",
                    self.page.get_by_role(
                        "button",
                        name=text
                    )
                )
            )

        if element.get("label") or element.get("labelText"):
            label = (element.get("labelText") or element.get("label"))
            candidates.append(
                (
                    95,
                    f"label={label}",
                    self.page.get_by_label(label)
                )
            )

        if tag == "a":
            if text:
                candidates.append(
                    (
                        95,
                        f"link-text={text}",
                        self.page.get_by_text(text, exact=True)
                    )
                )

                candidates.append(
                    (
                        90,
                        f"link-role={text}",
                        self.page.get_by_role(
                            "link",
                            name=re.compile(
                                f"^{re.escape(text)}$",
                                re.IGNORECASE
                            )
                        )
                    )
                )

            if element.get("title"):
                candidates.append(
                    (
                        85,
                        f"link-title={element['title']}",
                        self.page.locator(
                            f"a[title='{element['title']}']"
                        )
                    )
                )

        if tag == "a" and element.get("href"):
            candidates.append(
                (
                    100,
                    f"href={element['href']}",
                    self.page.locator(
                        f"a[href='{element['href']}']"
                    )
                )
            )

        # 90 - ID
        if element.get("id"):
            candidates.append(
                (
                    90,
                    f"id={element['id']}",
                    self.page.locator(f"#{element['id']}")
                )
            )

        # 95 - Role + Text
        if element.get("role") and text:
            try:
                candidates.append(
                    (
                        95,
                        f"role={element['role']} name={text}",
                        self.page.get_by_role(
                            element["role"],
                            name=text
                        )
                    )
                )
            except:
                pass

        # Aria Label fallback (buttons already handle aria above)
        if element.get("ariaLabel") and tag != "button":
            candidates.append(
                (
                    85,
                    f"aria={element['ariaLabel']}",
                    self.page.get_by_label(
                        element["ariaLabel"]
                    )
                )
            )
        
        # Title attribute
        if element.get("title"):
            candidates.append(
                (
                    85,
                    f"title={element['title']}",
                    self.page.locator(
                        f"[title='{element['title']}']"
                    )
                )
            )

        # 80 - alt
        if alt:
            print(f"Adding alt candidate: {alt}")
            candidates.append(
                (
                    80,
                    f"alt={alt}",
                    self.page.get_by_alt_text(alt)
                )
            )

        # 80 - Placeholder
        if element.get("placeholder"):
            candidates.append(
                (
                    80,
                    f"placeholder={element['placeholder']}",
                    self.page.get_by_placeholder(
                        element["placeholder"]
                    )
                )
            )

        # 80 - Name
        if element.get("name"):
            candidates.append(
                (
                    75,
                    f"name={element['name']}",
                    self.page.locator(
                        f"[name='{element['name']}']"
                    )
                )
            )

        # 75 - Input Value
        if (tag == "input"  and element.get("value")):
            candidates.append(
                (
                    65,
                    f"value={element['value']}",
                    self.page.locator(
                        f"input[value='{element['value']}']"
                    )
                )
            )

        # 70 - Input Type
        if (tag == "input" and element.get("type")):
            candidates.append(
                (
                    70,
                    f"type={element['type']}",
                    self.page.locator(
                        f"input[type='{element['type']}']"
                    )
                )
            )

        # 50 - Text (low priority — often matches non-button text nodes)
        if text and tag not in ["button", "a", "option", "select"]:
            candidates.append(
                (
                    50,
                    f"text={text}",
                    self.page.locator(tag).filter(
                        has_text=text)
                )
            )

        # Option elements — always scope by tag so we don't hit plain text nodes
        if tag == "option":
            option_text = (
                element.get("directText")
                or text
                or element.get("label")
                or element.get("value")
                or ""
            ).strip()
            option_value = (element.get("value") or "").strip()

            if option_text:
                contains_text = re.compile(
                    re.escape(option_text),
                    re.IGNORECASE
                )
                candidates.append(
                    (
                        200,
                        f"option-role={option_text}",
                        self.page.get_by_role(
                            "option",
                            name=contains_text
                        )
                    )
                )
                candidates.append(
                    (
                        190,
                        f"option:has-text={option_text}",
                        self.page.locator(
                            "option",
                            has_text=contains_text
                        )
                    )
                )
                candidates.append(
                    (
                        185,
                        f"option >> text={option_text}",
                        self.page.locator(
                            f"option:has-text('{option_text}')"
                        )
                    )
                )

            if option_value:
                candidates.append(
                    (
                        195,
                        f"option[value={option_value}]",
                        self.page.locator(
                            f"option[value='{option_value}']"
                        )
                    )
                )
                if option_text:
                    candidates.append(
                        (
                            205,
                            f"option[value={option_value}]"
                            f"={option_text}",
                            self.page.locator(
                                f"option[value='{option_value}']",
                                has_text=re.compile(
                                    re.escape(option_text),
                                    re.IGNORECASE
                                )
                            )
                        )
                    )

        if element.get("class"):
            class_name = element["class"].split()[0]
            candidates.append(
                (
                    10,
                    f"class={class_name}",
                    self.page.locator(
                        f".{class_name}"
                    )
                )
            )

        # Scoped input inside a known container (prefer id/name over bare input)
        if tag == "input" and element.get("containerId"):
            container_id = element["containerId"]
            if element.get("id"):
                candidates.append(
                    (
                        220,
                        f"#{container_id} input#{element['id']}",
                        self.page.locator(
                            f"#{container_id} "
                            f"input#{element['id']}"
                        )
                    )
                )
            elif element.get("name"):
                candidates.append(
                    (
                        215,
                        f"#{container_id} input[name={element['name']}]",
                        self.page.locator(
                            f"#{container_id} "
                            f"input[name='{element['name']}']"
                        )
                    )
                )
            elif element.get("type"):
                candidates.append(
                    (
                        210,
                        f"#{container_id} input[type={element['type']}]",
                        self.page.locator(
                            f"#{container_id} "
                            f"input[type='{element['type']}']"
                        )
                    )
                )
               
        return sorted(candidates,key=lambda x: x[0],reverse=True)

    def refine_locator_using_hierarchy(self,page,candidate):
        hierarchy = candidate.get("hierarchy", [])

        if not hierarchy:
            return None

        target_tag = candidate.get("tag", "").lower()
        target_id = candidate.get("id")
        target_name = candidate.get("name)")
        if target_tag == "input":
            target_text = candidate.get("label", "").strip()
        else:
            target_text = candidate.get("text", "").strip()

        locator_candidates = []
        if target_tag!= "li":
            # ------------------------------------------
            # Level 1
            # ---------------
            if len(hierarchy) >= 1:
                parent = hierarchy[0]
                parent_selector = self._hierarchy_selector(parent)
                if parent_selector:
                    locator_candidates.append(
                        f"{parent_selector} {target_tag}"
                    )

                if target_tag == "input":
                        parent_text = target_text
                        if parent_text:
                            parent_selector = (
                                f'{parent_selector}:has(:text-is("{parent_text}"))'
                            )
                            locator_candidates.append(
                                f"{parent_selector} {target_tag}"
                            )
                            
                            if target_id:
                                locator_candidates.append(
                                    f"{parent_selector} {target_tag}#{target_id}"
                                )


            # ------------------------------------------
            # Level 2
            # ------------------------------------------
            if len(hierarchy) >= 2:
                parent1 = hierarchy[0]
                parent2 = hierarchy[1]
                selector1 = self._hierarchy_selector(parent1)
                selector2 = self._hierarchy_selector(parent2)
                if selector1 and selector2:
                    locator_candidates.append(
                        f"{selector2} {selector1} {target_tag}"
                    )

                if target_tag == "input":
                    parent_text = target_text
                    if parent_text:
                        selector2 = (
                            f'{selector2}:has(:text-is("{parent_text}"))'
                        )
                        locator_candidates.append(
                            f"{selector2} {selector1} {target_tag}"
                        )

                        if target_id:
                            locator_candidates.append(
                                 f"{selector2} {selector1} {target_tag}#{target_id}"
                            )
                

            # ------------------------------------------
            # Level 3
            # ------------------------------------------
            if len(hierarchy) >= 3:
                parent1 = hierarchy[0]
                parent2 = hierarchy[1]
                parent3 = hierarchy[2]
                selector1 = self._hierarchy_selector(parent1)
                selector2 = self._hierarchy_selector(parent2)
                selector3 = self._hierarchy_selector(parent3)
                if selector1 and selector2 and selector3:
                    locator_candidates.append(
                        f"{selector3} "
                        f"{selector2} "
                        f"{selector1} "
                        f"{target_tag}"
                    )

                if target_tag == "input":
                    parent_text = target_text
                    if parent_text:
                        selector3 = (
                            f'{selector3}:has(:text-is("{parent_text}"))'
                        )
                        locator_candidates.append(
                            f"{selector3} "
                            f"{selector2} "
                            f"{selector1} "
                            f"{target_tag}"
                        )

                        if target_id:
                            locator_candidates.append(
                                f"{selector3} "
                                f"{selector2} "
                                f"{selector1} "
                                f"{target_tag}#{target_id}"
                            )

            # ------------------------------------------
            # Test candidates
            # ------------------------------------------
            for selector in locator_candidates:
                locator = None
                try:
                    locator = self.page.locator(selector)
                    count = locator.count()
                    print(
                        f"[Hierarchy Locator] "
                        f"{selector} -> count={count}"
                    )

                    if count==1:
                        return locator

                    if target_text != "" and (count==0 or count > 1):
                        locator = None
                        locator = self.page.locator(selector).filter(has_text=target_text)
                        count = locator.count()
                        print(
                            f"[Hierarchy Locator with text added] "
                            f"{locator} -> count={count}"
                        )
                        if count==1:
                            return locator
                except Exception as e:
                    print(
                        f"[Hierarchy Locator] "
                        f"Failed: {selector}: {e}"
                    )
            
            if target_text:
                selector = locator_candidates[-1]
                #selector = f'{locator_candidates[-1]}:has(:text-is("{target_text}"))'
            else:
                selector = locator_candidates[-1]
            print(
                f"[Hierarchy Locator] "
                f"Using last candidate for topmost check: {selector}"
            )
            try:
                locator = self.page.locator(selector)
                locator_count = locator.count()
                print(
                    f"[Hierarchy Locator] "
                    f"Final locator count={locator_count}"
                )

                # ------------------------------------------
                # First narrow down using target_text
                # ------------------------------------------
                if target_text and locator_count > 1:
                    matching_indexes = []

                    for index in range(locator_count):
                        candidate_locator = locator.nth(index)
                        try:
                            text = candidate_locator.inner_text().strip()
                            if target_text.lower() in text.lower():
                                matching_indexes.append(index)
                        except Exception as e:
                            print(
                                f"[Hierarchy Locator] "
                                f"Unable to get text for index "
                                f"{index}: {e}"
                            )
                    print(
                        f"[Hierarchy Locator] "
                        f"target_text='{target_text}' "
                        f"matched indexes={matching_indexes}"
                    )

                    # --------------------------------------
                    # No target_text matches
                    # --------------------------------------
                    if len(matching_indexes) == 0:
                        return None
                    # --------------------------------------
                    # Exactly one target_text match
                    # --------------------------------------

                    if len(matching_indexes) == 1:
                        locator = locator.nth(
                            matching_indexes[0]
                        )

                        # Important:
                        # It may be outside the viewport.
                        # Bring it into view before topmost check.
                        locator.scroll_into_view_if_needed()
                        is_topmost = locator.evaluate(r"""
                            el => {
                                const rect =
                                    el.getBoundingClientRect();
                                if (
                                    rect.width <= 0 ||
                                    rect.height <= 0
                                ) {
                                    return false;
                                }
                                const x =
                                    rect.left + rect.width / 2;
                                const y =
                                    rect.top + rect.height / 2;
                                const topElement =
                                    document.elementFromPoint(x, y);
                                if (!topElement) {
                                    return false;
                                }
                                return (
                                    topElement === el ||
                                    el.contains(topElement)
                                );
                            }
                        """)
                        print(
                            f"[Hierarchy Locator] "
                            f"Target text matched one element. "
                            f"After scroll topmost={is_topmost}"
                        )
                        if is_topmost:
                            return locator

                        return None

                    # --------------------------------------
                    # Multiple target_text matches
                    # --------------------------------------

                    if len(matching_indexes) > 1:
                        # Check only the target_text matches
                        topmost_indexes = []
                        for index in matching_indexes:
                            candidate_locator = locator.nth(index)
                            try:
                                candidate_locator.scroll_into_view_if_needed()
                                is_topmost = candidate_locator.evaluate(r"""
                                    el => {
                                        const rect =
                                            el.getBoundingClientRect();
                                        if (
                                            rect.width <= 0 ||
                                            rect.height <= 0
                                        ) {
                                            return false;
                                        }
                                        const x =
                                            rect.left + rect.width / 2;
                                        const y =
                                            rect.top + rect.height / 2;
                                        const topElement =
                                            document.elementFromPoint(x, y);

                                        if (!topElement) {
                                            return false;
                                        }

                                        return (
                                            topElement === el ||
                                            el.contains(topElement)
                                        );
                                    }
                                """)

                                if is_topmost:
                                    topmost_indexes.append(index)

                            except Exception as e:
                                print(
                                    f"[Hierarchy Locator] "
                                    f"Topmost check failed for "
                                    f"index={index}: {e}"
                                )

                        print(
                            f"[Hierarchy Locator] "
                            f"target_text topmost indexes="
                            f"{topmost_indexes}"
                        )

                        if len(topmost_indexes) == 1:
                            return locator.nth(
                                topmost_indexes[0]
                            )

                        if len(topmost_indexes) > 1:
                            return locator.nth(
                                topmost_indexes[0]
                            )
                        return None

                # ------------------------------------------
                # No target_text filtering required
                # ------------------------------------------
                topmost_indexes = locator.evaluate_all(r"""
                    elements => {
                        function isTopMost(el) {
                            const rect =
                                el.getBoundingClientRect();
                            if (
                                rect.width <= 0 ||
                                rect.height <= 0
                            ) {
                                return false;
                            }
                            const x =
                                rect.left + rect.width / 2;
                            const y =
                                rect.top + rect.height / 2;

                            const topElement =
                                document.elementFromPoint(x, y);
                            if (!topElement) {
                                return false;
                            }

                            return (
                                topElement === el ||
                                el.contains(topElement)
                            );
                        }

                        return elements
                            .map((el, index) => ({
                                index,
                                isTopMost: isTopMost(el)
                            }))
                            .filter(item => item.isTopMost)
                            .map(item => item.index);
                    }

                """)

                print(
                    f"[Hierarchy Locator] "
                    f"topmost indexes={topmost_indexes}"
                )

                if len(topmost_indexes) == 1:
                    return locator.nth(
                        topmost_indexes[0]
                    )

                if len(topmost_indexes) > 1:
                    return locator.nth(
                        topmost_indexes[0]
                    )

                return None
                
            except Exception as e:
                print(
                    f"[Hierarchy Locator] "
                    f"Topmost check failed for "
                    f"{selector}: {e}"
                )
                return None

    def findLocatorMatchWithText(self,locator,topmost_indexes,target_text):
        print(
            f"[Hierarchy Locator] "
            f"Multiple topmost elements. "
            f"Applying target_text='{target_text}'"
        )

        matching_indexes = []

        for index in topmost_indexes:
            element_locator = locator.nth(index)
            try:
                text = element_locator.inner_text().strip()
                if target_text.lower() in text.lower():
                    matching_indexes.append(index)
            except Exception:
                continue

        print(
            f"[Hierarchy Locator] "
            f"Text matching topmost indexes="
            f"{matching_indexes}"
        )

        # ----------------------------------
        # target_text gives exactly one
        # ----------------------------------

        if len(matching_indexes) == 1:
            return locator.nth(
                matching_indexes[0]
            )

        # ----------------------------------
        # target_text gives multiple
        # ----------------------------------

        if len(matching_indexes) > 1:
            return locator.nth(
                matching_indexes[0]
            )

        # ----------------------------------
        # target_text gives zero
        # ----------------------------------
        #return None

        # No target_text available.
        # Multiple topmost -> first one.
        return locator.nth(
            topmost_indexes[0]
        )

    def _build_hierarchy_locator(self,candidate,hierarchy,level):
        target_text = candidate.get("text", "").strip()
        
        if not target_text:
            return None

        locator = None
        for parent in hierarchy[:level]:
            parent_locator = self._build_parent_locator(parent)
            if parent_locator is None:
                continue

            if locator is None:
                locator = parent_locator
            else:
                locator = locator.locator(parent_locator)

        if locator is None:
            return None
        
        # Find the original target inside the hierarchy
        return locator.get_by_text(target_text,exact=True)

    def _build_parent_selector(self, parent):
        if parent.get("dataTestId"):
            return f"[data-testid='{parent['dataTestId']}']"

        if parent.get("dataCy"):
            return f"[data-cy='{parent['dataCy']}']"

        if parent.get("id"):
            return f"#{parent['id']}"

        tag = parent.get("tag", "div")
        class_name = parent.get("className", "").strip()

        if class_name:
            classes = [c for c in class_name.split() if c]

            if classes:
                return tag + "".join(f".{self._escape_css_class(c)}" for c in classes)

        return tag

    def _escape_css_class(self, value):
        return value.replace("\\", "\\\\").replace(".", "\\.")

    def _hierarchy_selector(self, parent):
        tag = parent.get("tag", "").strip()
        element_id = parent.get("id", "").strip()
        class_name = parent.get("className", "").strip()
        data_test_id = parent.get("dataTestId", "").strip()
        data_cy = parent.get("dataCy", "").strip()
        role = parent.get("role", "").strip()
        aria_label = parent.get("ariaLabel", "").strip()


        # ------------------------------------------
        # 1. data-testid
        # ------------------------------------------
        if data_test_id:
            return (
                f"[data-testid="
                f"'{data_test_id}']"
            )

        # ------------------------------------------
        # 2. data-cy
        # ------------------------------------------
        if data_cy:
            return (
                f"[data-cy="
                f"'{data_cy}']"
            )

        # ------------------------------------------
        # 3. ID
        # ------------------------------------------
        if element_id:
            return f"#{element_id}"

        # ------------------------------------------
        # 4. ARIA label
        # ------------------------------------------
        if role and aria_label:
            return (
                f"{tag or '*'}"
                f"[role='{role}']"
                f"[aria-label='{aria_label}']"
            )

        # ------------------------------------------
        # 5. Class
        # ------------------------------------------
        if class_name:
            classes = [
                c.strip()
                for c in class_name.split()
                if c.strip()
            ]

            if classes:
                selector = tag or "*"
                for cls in classes:
                    # Basic CSS escaping
                    escaped = (
                        cls
                        .replace("\\", "\\\\")
                        .replace(".", "\\.")
                        .replace(":", "\\:")
                    )
                    selector += f".{escaped}"

                return selector

        # ------------------------------------------
        # 6. Tag fallback
        # ------------------------------------------
        if tag:
            return tag

        return None

    def scroll_element_into_view(self, locator):
        locator = locator.first

        return locator.evaluate("""
            el => {

                function isScrollable(element) {
                    const style = getComputedStyle(element);

                    return (
                        element.scrollHeight > element.clientHeight &&
                        ["auto", "scroll"].includes(style.overflowY)
                    );
                }

                // ---------------------------------------------
                // Find nearest scrollable ancestor
                // ---------------------------------------------
                let container = el.parentElement;

                while (container && !isScrollable(container)) {
                    container = container.parentElement;
                }

                // ---------------------------------------------
                // No scrollable ancestor
                // ---------------------------------------------
                if (!container) {
                    el.scrollIntoView({
                        behavior: "instant",
                        block: "center",
                        inline: "nearest"
                    });

                    return {
                        scrolled: true,
                        hasScrollableContainer: false
                    };
                }

                // ---------------------------------------------
                // Scroll target to vertical center
                // ---------------------------------------------
                const containerRect =
                    container.getBoundingClientRect();

                const targetRect =
                    el.getBoundingClientRect();

                const targetTop =
                    targetRect.top -
                    containerRect.top +
                    container.scrollTop;

                const targetCenter =
                    targetTop +
                    (targetRect.height / 2);

                const newScrollTop =
                    targetCenter -
                    (container.clientHeight / 2);

                const maxScrollTop =
                    container.scrollHeight -
                    container.clientHeight;

                const finalScrollTop =
                    Math.max(
                        0,
                        Math.min(
                            newScrollTop,
                            maxScrollTop
                        )
                    );

                container.scrollTop = finalScrollTop;

                return {
                    scrolled: true,
                    hasScrollableContainer: true
                };
            }
        """)
        
    def is_locator_topmost(self, locator):
        locator = locator.first

        return locator.evaluate("""
            element => {
                const rect =
                    element.getBoundingClientRect();
                const inViewport =
                    rect.bottom > 0 &&
                    rect.right > 0 &&
                    rect.top < window.innerHeight &&
                    rect.left < window.innerWidth;
                if (!inViewport) {
                    return false;
                }

                const centerX =
                    rect.left +
                    rect.width / 2;
                const centerY =
                    rect.top +
                    rect.height / 2;
                const topElement =
                    document.elementFromPoint(
                        centerX,
                        centerY
                    );

                return (
                    topElement === element ||
                    (topElement &&
                    element.contains(topElement))
                );
            }
        """)
        
    def scroll_element(self, locator, element, scroll_info):
        
        in_viewport = element.get("inViewport", False)
        needs_scroll = scroll_info.get("needsScroll", False)
        is_obstructed = element.get("isObstructed", False)

        if needs_scroll or (in_viewport and is_obstructed):

            scroll_type = scroll_info.get("scrollType")

            if scroll_type == "page":

                locator.evaluate("""
                    element => {
                        const rect = element.getBoundingClientRect();

                        const targetY =
                            window.scrollY +
                            rect.top -
                            (window.innerHeight / 2) +
                            (rect.height / 2);

                        window.scrollTo({
                            top: targetY,
                            behavior: 'instant'
                        });
                    }
                """)

                return True

            if scroll_type == "container":

                depth = scroll_info.get("scrollDepth")

                locator.evaluate("""
                    (element, depth) => {

                        function isScrollable(node) {

                            if (!node) {
                                return false;
                            }

                            const style =
                                window.getComputedStyle(node);

                            const overflowY =
                                style.overflowY;

                            const overflowX =
                                style.overflowX;

                            const canScrollY =
                                ['auto', 'scroll', 'overlay'].includes(
                                    overflowY
                                ) &&
                                node.scrollHeight >
                                    node.clientHeight + 1;

                            const canScrollX =
                                ['auto', 'scroll', 'overlay'].includes(
                                    overflowX
                                ) &&
                                node.scrollWidth >
                                    node.clientWidth + 1;

                            return canScrollY || canScrollX;
                        }


                        const containers = [];

                        let current =
                            element.parentElement;

                        while (
                            current &&
                            current !== document.body
                        ) {

                            if (isScrollable(current)) {
                                containers.push(current);
                            }

                            current =
                                current.parentElement;
                        }


                        const container =
                            containers[depth];

                        if (!container) {
                            return false;
                        }


                        const elementRect =
                            element.getBoundingClientRect();

                        const containerRect =
                            container.getBoundingClientRect();


                        const elementCenter =
                            elementRect.top +
                            elementRect.height / 2;

                        const containerCenter =
                            containerRect.top +
                            containerRect.height / 2;


                        const delta =
                            elementCenter -
                            containerCenter;


                        container.scrollTop += delta;

                        return true;
                    }
                """, depth)

                return True

        return False

    def _prepare_locator(self, locator):

        if not locator:
            return None

        try:

            if locator.count() == 0:
                return None

            locator = locator.first

            if not locator.is_visible():
                return None

            scroll_info = self.observer.get_scroll_info(locator)

            if scroll_info.get("needsScroll"):

                self.scroll_element(
                    locator,
                    scroll_info
                )

                # Give browser a moment to apply scroll
                locator.page.wait_for_timeout(100)

            return locator

        except Exception:
            return None

    def scroll_until_usable(self,locator,element,max_attempts=5):

        for _ in range(max_attempts):

            if locator.count() == 0:
                return False

            if not locator.first.is_visible():
                return False

            locator = locator.first

            # -----------------------------
            # Check topmost first
            # -----------------------------
            if self.is_locator_topmost(locator):
                return True

            # -----------------------------
            # Determine what needs scrolling
            # -----------------------------
            scroll_info = (
                self.observer.get_scroll_info(locator)
            )

            if not scroll_info.get("needsScroll"):
                return False

            # -----------------------------
            # Perform one controlled scroll
            # -----------------------------
            did_scroll = self.scroll_element(
                locator,element,
                scroll_info
            )

            if not did_scroll:
                return False

            # -----------------------------
            # Wait for layout/scroll update
            # -----------------------------
            locator.page.wait_for_timeout(100)

        # Final check
        return (
            locator.count() > 0 and
            locator.first.is_visible() and
            self.is_locator_topmost(locator)
        )