from core.observer import UIObserver
from core.smart_dropdown_handler import SmartDropdownHandler


class TabManager:

    def __init__(self, context):
        self.context = context

    def capture_tabs(self):
        """
        Capture the currently opened browser pages.
        Call this BEFORE clicking.
        """
        return set(self.context.page.context.pages)

    def switch_to_new_tab(self, previous_tabs):
        try:
            page = self.context.page
            #page.wait_for_timeout(1000)
            #self.context.page_synchronizer.wait_for_dom_stable()
            current_tabs = set(page.context.pages)
            new_tabs = current_tabs - previous_tabs

            if not new_tabs:
                return False

            new_page = list(new_tabs)[0]
            new_page.wait_for_load_state("domcontentloaded")
            try:
                new_page.wait_for_function(
                    "() => document.readyState === 'complete'"
                )
            except:
                pass

            try:
                new_page.wait_for_load_state(
                    "networkidle"
                )
            except:
                pass

            # -----------------------------
            # Update shared context
            # -----------------------------

            self.context.page = new_page
            self.context.observer = UIObserver(new_page)
            self.context.dropdown_handler = (
                SmartDropdownHandler(new_page)
            )

            self.context.page_synchronizer.set_page(
                new_page
            )

            # -----------------------------
            # Update Executor references
            # -----------------------------
            self.context.executor.page = new_page
            self.context.executor.observer = (
                self.context.observer
            )
            self.context.executor.dropdown_handler = (
                self.context.dropdown_handler
            )
            self.context.page_synchronizer.wait_for_dom_stable()
            print(
                f"✅ Switched to new tab: "
                f"{new_page.url}"
            )
            return True

        except Exception as ex:

            print(
                f"No new tab detected: {ex}"
            )

            return False