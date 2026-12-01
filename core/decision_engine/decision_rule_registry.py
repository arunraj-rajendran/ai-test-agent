from core.decision_engine.rules.modal_rule import ModalRule
from core.decision_engine.rules.navigation_rule import NavigationRule
from core.decision_engine.rules.spinner_rule import SpinnerRule
from core.decision_engine.rules.toast_rule import ToastRule
from core.decision_engine.rules.validation_rule import ValidationRule


class DecisionRuleRegistry:
    """
    Registers all Decision Engine rules.

    Rules are evaluated in the order they are returned.
    """

    @staticmethod
    def get_rules():

        return [

            #
            # Critical
            #
            ValidationRule(),

            #
            # Blocking UI
            #
            ModalRule(),

            SpinnerRule(),

            #
            # Navigation
            #
            NavigationRule(),

            #
            # Notifications
            #
            ToastRule(),

        ]