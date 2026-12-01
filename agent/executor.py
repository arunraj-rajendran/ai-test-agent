from agent import planner
from agent.execution.actions.click_table_action import ClickTableAction
from agent.execution.table_matcher import TableMatcher
from agent.locator.ai_locator_service import AILocatorService
from agent.locator.locator_builder import LocatorBuilder
from agent.locator.locator_service import LocatorService
from agent.synchronization.page_synchronizer import PageSynchronizer
from agent.tab.tab_manager import TabManager
from core.observer import UIObserver
from core.resolver import ElementResolver
from core.retry_manager import RetryManager
from core.smart_dropdown_handler import SmartDropdownHandler
from agent.execution.execution_services import ExecutionServices
from agent.execution.action_registry import ActionRegistry
from agent.execution.action_executor import ActionExecutor
from agent.execution.element_service import ElementService
from agent.execution.actions.navigation_action import NavigationAction
from agent.execution.actions.verify_title_action import VerifyTitleAction
from agent.execution.execution_step import ExecutionStep
from agent.execution.actions.wait_for_text_action import WaitForTextAction
from agent.execution.actions.verify_text_action import VerifyTextAction
from agent.execution.actions.select_option_action import SelectOptionAction
from agent.execution.actions.type_action import TypeAction
from agent.execution.actions.click_action import ClickAction
from core.execution_state.snapshot import SnapshotBuilder
from core.execution_state.analyzer import ExecutionAnalyzer
from agent.execution.post_action_processor import PostActionProcessor
from core.decision_engine.decision_engine import DecisionEngine
from agent.observation.transient_ui_observer import (TransientUIObserver)
from agent.execution.actions.verify_toast_action import VerifyToastAction
from agent.execution.actions.verify_table_row_action import VerifyTableRowAction
from agent.execution.actions.upload_file_action import UploadFileAction
from agent.execution.actions.verify_file_attached_action import VerifyFileAttachedAction
from agent.execution.actions.verify_upload_success_action import VerifyUploadSuccessAction
from agent.execution.actions.remove_file_action import RemoveFileAction
from agent.execution.actions.verify_field_readonly_action import VerifyFieldReadonlyAction
from agent.execution.actions.verify_field_not_displayed_action import VerifyFieldNotDisplayedAction
from agent.execution.actions.verify_element_not_displayed_action import VerifyElementNotDisplayedAction
from agent.execution.actions.verify_element_disabled_action import VerifyElementDisabledAction
from agent.execution.actions.verify_label_value_action import VerifyLabelValueAction


class Executor:

    def __init__(self, page, reporter, screenshot_manager, user_prompt):

        self.page = page
        self.observer = UIObserver(page)
        self.resolver = ElementResolver()
        self.retry_manager = RetryManager()
        self.reporter = reporter
        self.screenshot_manager = screenshot_manager
        self.dropdown_handler = SmartDropdownHandler(page)
        self.page_synchronizer = PageSynchronizer(self.page)
        self.transient_ui_observer = TransientUIObserver(self.page)
        self.transient_ui_observer.start()
        self.agent_prompt = user_prompt
        self.table_matcher = TableMatcher()
        
        # Services (built before the shared services bag that depends on them)
        self.locator_builder = LocatorBuilder(self.page)

        self.locator_service = LocatorService(
            self.page,
            self.retry_manager,
            self.locator_builder,
            self.page_synchronizer
        )

        self.ai_locator_service = AILocatorService(
            planner,
            self.locator_builder,
            self.locator_service
        )

        self.element_service = ElementService(
            self.page,
            self.observer,
            self.resolver,
            self.retry_manager,
            self.page_synchronizer,
            self.reporter,
            self.screenshot_manager,
            self.table_matcher
        )

        # Shared services used by all actions
        self.services = ExecutionServices(
            page=self.page,
            observer=self.observer,
            resolver=self.resolver,
            retry_manager=self.retry_manager,
            reporter=self.reporter,
            screenshot_manager=self.screenshot_manager,
            dropdown_handler=self.dropdown_handler,
            agent_prompt=self.agent_prompt,
            executor=self,
            page_synchronizer=self.page_synchronizer,
            locator_service=self.locator_service,
            ai_locator_service=self.ai_locator_service,
            element_service=self.element_service,
            transient_ui_observer=self.transient_ui_observer
        )

        self.post_action_processor = PostActionProcessor()

        # TabManager needs the services bag, so it is created afterwards
        self.tab_manager = TabManager(self.services)
        self.services.tab_manager = self.tab_manager

        self.snapshot_builder = SnapshotBuilder()
        self.execution_analyzer = ExecutionAnalyzer()

        # Action infrastructure
        self.registry = ActionRegistry()

        self.decision_engine = DecisionEngine()

        self.action_executor = ActionExecutor(
            self.services,
            self.registry,
            self.snapshot_builder,
            self.execution_analyzer,
            self.decision_engine
        )

        self.registry.register(
            [
                "open_url",
                "navigate",
                "go_to",
                "navigate_to",
                "open",
                "go_to_url",
                "go"
            ],
            NavigationAction(self.services)
        )

        self.registry.register(
            "verify_title",
            VerifyTitleAction(self.services)
        )

        self.registry.register(
            "wait_for_text",
            WaitForTextAction(self.services)
        )

        self.registry.register(
            "verify_text",
            VerifyTextAction(self.services)
        )


        self.registry.register(
            "verify_label_value",
            VerifyLabelValueAction(self.services)
        )

        self.registry.register(
            "select_option",
            SelectOptionAction(self.services)
        )

        for action in [
            "type",
            "send_keys",
            "set_value",
            "fill_textfield",
            "enter_text",
            "fill_field"
        ]:
            self.registry.register(
                action,
                TypeAction(self.services)
            )

        self.registry.register(
            "click",
            ClickAction(self.services)
        )

        self.registry.register(
            "verify_field_readonly",
            VerifyFieldReadonlyAction(self.services)
        )

        self.registry.register(
            "verify_field_not_displayed",
            VerifyFieldNotDisplayedAction(self.services)
        )

        self.registry.register(
            [
                "verify_element_not_displayed",
                "verify_field_not_displayed"
            ],
            VerifyElementNotDisplayedAction(self.services)
        )

        self.registry.register(
            "verify_element_disabled",
            VerifyElementDisabledAction(self.services)
        )

        self.registry.register(
            "upload_file",
            UploadFileAction(self.services)
        )

        self.registry.register(
            "verify_file_attached",
            VerifyFileAttachedAction(self.services)
        )

        self.registry.register(
            "verify_upload_success",
            VerifyUploadSuccessAction(self.services)
        )

        self.registry.register(
            "remove_file",
            RemoveFileAction(self.services)
        )

        self.registry.register(
            "verify_toast",
            VerifyToastAction(self.services)
        )

        self.registry.register(
            "verify_table_row",
            VerifyTableRowAction(self.services)
        )

        self.registry.register(
            "click_table_action",
            ClickTableAction(self.services)
        )

    def normalize_url(self, url):

        if not url:
            return url

        if url.startswith("https"):
            return url

        return "https://" + url

    def execute_steps(self, steps):
        print("\nEXECUTING STEPS...\n")
        test_observation_boundary = (self.transient_ui_observer.mark())
        for step in steps:
            action = step.get("action").lower()

            if action == "select_option":
                target = step.get("target") or ""
            else:
                target = step.get("target") or step.get("value") or ""
            if action == "upload_file":
                value = step.get("value", "")
            else:
                value = step.get("value") or step.get("target")
            context = step.get("context") or ""
            optional = step.get("optional") or ""
            timeout = step.get("timeout") or 30
            selector = step.get("selector")
            blur = step.get("blur") or False
            action_name = step.get("action_name") or ""
            table = step.get("table") or ""
            match = step.get("match") or None
            element_type = step.get("element_type") or ""

            # ------------ File Upload Parameters ------------
            multiple = step.get("multiple", False)
            upload_method = step.get(
                "upload_method",
                "input"
            )
            replace = step.get("replace", False)

            execution_step = ExecutionStep(
                action=action,
                target=target,
                value=value,
                context=context,
                optional=optional,
                timeout=timeout,
                selector=selector,
                blur=blur,
                table=table,
                action_name=action_name,
                match=match,
                element_type=element_type,
                # File Upload Parameters
                multiple=multiple,
                upload_method=upload_method,
                replace=replace
            )

            print(f"\nRunning step: {action} -> {target or value} -> {context}")
            observation_boundary = (
                self.transient_ui_observer.mark()
            )
            if self.registry.supports(action):
                context = self.action_executor.execute(execution_step, observation_boundary)

                self.post_action_processor.process(self.services, context)
                continue

            # Synchronize AFTER action
            #self.page_synchronizer.wait_for_page_ready()
