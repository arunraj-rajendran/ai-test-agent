from abc import ABC, abstractmethod
import time


class BaseAction(ABC):

    def __init__(self, context):
        self.ctx = context

    @abstractmethod
    def execute(self, step):
        pass

    # ==========================================================
    # Frequently used services
    # ==========================================================

    @property
    def page(self):
        return self.ctx.page

    @property
    def elements(self):
        return self.ctx.element_service

    @property
    def locators(self):
        return self.ctx.locator_service

    @property
    def ai(self):
        return self.ctx.ai_locator_service

    @property
    def sync(self):
        return self.ctx.page_synchronizer

    @property
    def tabs(self):
        return self.ctx.tab_manager

    @property
    def observer(self):
        return self.ctx.observer

    #@property
    #def table_observer(self):
    #    return self.ctx.table_observer

    @property
    def resolver(self):
        return self.ctx.resolver

    @property
    def reporter(self):
        return self.ctx.reporter

    @property
    def screenshots(self):
        return self.ctx.screenshot_manager

    @property
    def dropdown(self):
        return self.ctx.dropdown_handler

    @property
    def executor(self):
        return self.ctx.executor

    @property
    def transient_ui_observer(self):
        return self.ctx.transient_ui_observer

    # ----------------------------------------------------------
    # Common Helpers
    # ----------------------------------------------------------

    def create_step_name(self, step):
        return step.step_name()
        
    def start_timer(self):
        return time.time()

    def duration(self, start_time):
        return round(
            (time.time() - start_time) * 1000
        )

    def capture(self, step_name, failed=False):
        if failed:
            step_name = f"FAILED_{step_name}"
        return self.ctx.screenshot_manager.capture(
            self.ctx.page,
            step_name
        )

    def resolve_locator(self, matched_element):
        return self.locators.resolve_locator_with_healing(
            matched_element
        )

    def report_success(
        self,
        start_time,
        step,
        actual,
        expected
    ):

        self.ctx.reporter.add_step(
            step.step_name,
            "PASSED",
            action=step.action,
            target=step.target,
            #context=step.context,
            actual=actual,
            expected=expected,
            screenshot=self.capture(step.step_name),
            duration_ms=self.duration(start_time)
        )

    def report_failure(
        self,
        start_time,
        step,
        actual,
        expected,
        error
    ):

        self.ctx.reporter.add_step(
            step.step_name,
            "FAILED",
            error=str(error),
            action=step.action,
            target=step.target,
            actual=actual,
            expected=expected,
            screenshot=self.capture(
                step.step_name,
                failed=True
            ),
            duration_ms=self.duration(start_time)
        )

    def report_table_success(
        self,
        start_time,
        step,
        table_name,
        match,
        actual
    ):

        self.ctx.reporter.add_step(
            step.step_name,
            "PASSED",
            action=step.action,
            target=step.target,
            actual=actual,
            table_name=table_name,
            match=match,
            screenshot=self.capture(step.step_name),
            duration_ms=self.duration(start_time)
        )

    def report_table_failure(
        self,
        start_time,
        step,
        table_name,
        match,
        actual,
        error
    ):

        self.ctx.reporter.add_step(
            step.step_name,
            "FAILED",
            error=str(error),
            action=step.action,
            target=step.target,
            actual=actual,
            table_name=table_name,
            match=match,
            screenshot=self.capture(
                step.step_name,
                failed=True
            ),
            duration_ms=self.duration(start_time)
        )

    # ==========================================================
    # Locator Helpers
    # ==========================================================

    def find_element(
        self,
        target,
        context,
        element_type="clickable"
    ):
        return self.elements.find_element_with_healing(
            target=target,
            context=context,
            element_type=element_type
        )

    def resolve_locator(
        self,
        matched_element
    ):
        return self.locators.resolve_locator_with_healing(
            matched_element
        )

    def require_element(
        self,
        step,
        element_type="clickable"
    ):

        matched = self.find_element(
            target=step.display_target,
            context=step.context,
            element_type=element_type
        )

        if matched:
            return matched

        if (element_type == "clickable" and matched == None):
                matched = self.find_element(
                target=step.display_target,
                context=step.context,
                element_type="clickable-OffScreenElements"
            )

        if matched:
            return matched

        return None

    def require_locator(
        self,
        step,
        element_type="clickable"
    ):

        matched = self.require_element(
            step,
            element_type
        )

        return self.resolve_locator(
            matched
        )

    def resolve_locator_with_fallback(
        self,
        matched_element,
        step,
        element_type="clickable"
    ):
        locator = None
        matched_candidates = None

        if matched_element:
            # Without context, don't scope locators by card/section title
            if not step.context:
                matched_element["cardTitle"] = None
            locator = self.locators.get_locator(
                matched_element
            )

        if locator:
            return locator

        print("Primary locator failed. Trying AI healing...")

        elements = self.elements.return_elements(
            element_type
        )

        if element_type == "dropdown":
            matched_candidates = self.resolver.find_top_match(
                elements,
                step.value,
                step.context
            )

            locator = self.ai.ai_locator_healing(
                matched_candidates,
                step.step_name,
                self.ctx.agent_prompt,
                step.value,
                step.context
            )
        else:
            matched_candidates = self.resolver.find_top_match(
                elements,
                step.display_target,
                step.context
            )

            locator = self.ai.ai_locator_healing(
                matched_candidates,
                step.step_name,
                self.ctx.agent_prompt,
                step.display_target,
                step.context
            )

        return locator

    def get_clickable_locator_for_span(self,span_locator):
        locator = self.locators.get_clickable_input_for_span(span_locator)
        return locator

    def click_locator(
        self,
        locator,
        matched_element,
        step
    ):
        previous_tabs = self.tabs.capture_tabs()

        try:

            if self.elements.is_dropdown_option(
                matched_element
            ):

                self.dropdown.select(
                    step.display_target
                )

            else:
                count = locator.count()
                if count == 0:
                    raise Exception(f"Locator matched 0 elements: {locator}")
                if count > 1:
                    raise Exception(f"Ambiguous locator matched {count} elements: {locator}")

                locator.click(timeout=5000)
                #locator.first.click(
                #    timeout=5000
                #)

        except Exception as e:
            print(f"❌ NORMAL CLICK FAILED: {e}")
            raise
            """ locator.evaluate(
                "el => el.click()"
            )

            print("✅ JS Click executed") """

        self.tabs.switch_to_new_tab(
            previous_tabs
        )

        #self.sync.wait_for_dom_stable()