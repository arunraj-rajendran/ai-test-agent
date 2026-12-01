from agent.planner import create_execution_plan
from agent.executor import Executor
from core.browser import BrowserManager
import re
import json
from core.report.reporter import Reporter
from core.report.screenshot_manager import ScreenshotManager
from core.report.html_reporter import HtmlReporter
from core.report.history_reporter import HistoryReporter
import os

html_reporter = HtmlReporter()
reporter = Reporter()
screenshot_manager = ScreenshotManager(execution_dir=reporter.execution_dir)
history_reporter = HistoryReporter(reports_dir=reporter.reports_dir)


GENERIC_TARGETS = [
    "select",
    "continue",
    "edit",
    "remove",
    "add",
    "choose",
    "apply",
    "view details",
    "close",
    "update",
    "delete",
    "cancel",
    "submit",
    "book",
    "reserve"
]

# Table actions that should be normalized to generic click actions
GENERIC_TABLE_ACTIONS = {
    "cancel",
    "continue",
    "close",
    "apply",
    "submit",
    "save",
    "select",
    "add",
    "book",
    "reserve",
}

# Only split when remaining text starts with a clear context preposition.
# Keeps labels like "Add Movement" intact; splits "Add for Movement".
CONTEXT_PREFIX = re.compile(
    r"^(for|under|in|on|with|within|inside|next to|beside)\s+(.+)$",
    flags=re.IGNORECASE
)


def _normalized_text(value):
    return re.sub(r"\s+", " ", str(value).strip().lower())


def _prompt_tokens(user_prompt):
    return set(
        token
        for token in re.findall(
            r"[a-zA-Z0-9@!?#._+\-]+",
            user_prompt.lower()
        )
        if len(token) >= 2
    )


def _plan_contains_user_values(user_prompt, plan):
    """Return False when the generated plan is unrelated to the user prompt."""

    steps = plan.get("steps", [])

    if not isinstance(steps, list) or not steps:
        return False

    # 1. If the user supplied a URL, the generated navigation step
    #    must contain that URL.
    prompt_urls = re.findall(
        r"https?://[^\s]+",
        user_prompt,
        flags=re.IGNORECASE
    )

    for url in prompt_urls:

        url_found = any(
            isinstance(step, dict)
            and step.get("action") in {
                "navigate",
                "go_to",
                "open_url"
            }
            and url.lower().rstrip("/")
            in str(step.get("value", "")).lower().rstrip("/")
            for step in steps
        )

        if not url_found:
            return False

    # 2. Extract explicit values from Enter / Type / Input instructions.
    explicit_values = []

    for match in re.finditer(
        r"\b(?:enter|type|input)\s+(.+?)\s+(?:in|into|on)\s+[^\n]+",
        user_prompt,
        flags=re.IGNORECASE,
    ):
        explicit_values.append(match.group(1).strip())

    for match in re.finditer(
        r"\b(?:enter|type|input)\s+([^\n]+)",
        user_prompt,
        flags=re.IGNORECASE,
    ):
        text = match.group(1).strip()

        if text:
            explicit_values.append(text)

    # Extract explicit values from Select / Choose / Pick instructions.
    for match in re.finditer(
        r"\b(?:select|choose|pick)\s+(.+?)(?:\s+from\s+|\s+in\s+|\s+under\s+|\s+on\s+|$)",
        user_prompt,
        flags=re.IGNORECASE,
    ):
        explicit_values.append(match.group(1).strip())

    plan_text = _normalized_text(
        json.dumps(
            plan,
            ensure_ascii=False
        )
    )

    # Ignore generic field names. We are looking for distinctive values.
    distinctive_values = [
        value.lower()
        for value in explicit_values
        if len(value.strip()) >= 3
        and value.lower().strip()
        not in {
            "username",
            "password",
            "mobile number",
            "date"
        }
    ]

    # If the prompt contains distinctive explicit values,
    # at least one must appear in the generated plan.
    if distinctive_values:

        if not any(
            value in plan_text
            for value in distinctive_values
        ):
            return False

    # 3. Final lightweight overlap check.
    # This catches completely unrelated canned examples.
    meaningful_prompt_tokens = _prompt_tokens(user_prompt)

    generic_tokens = {
        "open",
        "click",
        "enter",
        "type",
        "input",
        "select",
        "choose",
        "pick",
        "wait",
        "verify",
        "text",
        "button",
        "field",
        "from",
        "the",
        "and",
        "for",
        "on",
        "in",
        "to",
        "with",
        "is",
        "displayed"
    }

    meaningful_prompt_tokens -= generic_tokens

    plan_tokens = _prompt_tokens(plan_text)

    overlap = meaningful_prompt_tokens & plan_tokens

    return bool(
        overlap
        or prompt_urls
        or distinctive_values
    )


def validate_execution_plan(user_prompt, plan):
    """
    Validate that the generated execution plan is structurally
    and semantically related to the user prompt.
    """

    if not isinstance(plan, dict):
        return False, "Plan is not a JSON object"

    if (
        not isinstance(plan.get("steps"), list)
        or not plan["steps"]
    ):
        return False, "Plan has no steps"

    for index, step in enumerate(
        plan["steps"],
        start=1
    ):

        if not isinstance(step, dict):
            return False, f"Step {index} is not an object"

        if not step.get("action"):
            return False, f"Step {index} has no action"

    if not _plan_contains_user_values(
        user_prompt,
        plan
    ):
        return (
            False,
            "Generated plan is not sufficiently related "
            "to the user prompt"
        )

    return True, "OK"


def normalize_step(step):

    if step.get("action") != "click":
        return step

    target = step.get("target", "").strip()

    if not target:
        return step

    target_lower = target.lower()

    for generic in GENERIC_TARGETS:

        # Require a word boundary so "addition"
        # doesn't match "add"
        if not re.match(
            rf"^{re.escape(generic)}(\s+|$)",
            target_lower
        ):
            continue

        remaining = target[len(generic):].strip()

        if not remaining:
            return step

        match = CONTEXT_PREFIX.match(remaining)

        # No preposition → keep full label as target
        # e.g. "Add Movement", "Edit User"
        if not match:
            return step

        context = match.group(2).strip()

        if not context:
            return step

        step["target"] = generic.title()

        if generic == "view details":
            step["target"] = "View Details"

        step["context"] = context

        return step

    return step


# Normalize click_table_action steps to generic click actions
# on known table actions
def normalize_table_action(step):

    if step.get("action") != "click_table_action":
        return step

    action_name = step.get(
        "action_name",
        ""
    ).strip()

    if not action_name:
        return step

    if action_name.lower() not in GENERIC_TABLE_ACTIONS:
        return step

    context = None

    table = step.get(
        "table",
        ""
    ).strip()

    if table:

        table_lower = table.lower()

        if table_lower.endswith("s"):
            table = table[:-1]

        context = table

    step["action"] = "click"
    step["target"] = action_name

    if context:
        step["context"] = context

    step.pop("table", None)
    step.pop("action_name", None)
    step.pop("match", None)

    return step


def normalize_execution_plan(plan):

    for step in plan.get("steps", []):

        normalize_step(step)
        normalize_table_action(step)

    return plan


def main():

    user_prompt = """Open https://nextgen-qa.iom.int/auth
    Click on sign in with IOM account
    Click on Case Management
    Click on Case List
    Enter IOM000000113 in Internal case number
    Click on search
    Click on IOM000000113
    Click on Assistances
    Click on Add
    Verfy Integration button is disabled
    Click on Movement
    Select RE0539 from Project id dropdown
    select Air from Final Destination type dropdown
    Select Toronto Pearson International Airport (YYZ) from Final Destination dropdown
    Select 03TR - NSAC REPUBLIC OF TÜRKIYE from Implementing mission dropdownn
    Click on Add for WBL
    Select Cash from Delivery Modality
    Click on Apply to whole family group
    Click on Add Assistance
    """


    """ MAX_RETRIES = 3

    expected_waits = user_prompt.lower().count(
        "wait"
    )

    execution_plan = None

    for attempt in range(MAX_RETRIES):

        execution_plan = create_execution_plan(user_prompt)

        # Validate that the generated plan actually
        # belongs to the current user prompt.
        is_valid, validation_reason = validate_execution_plan(user_prompt,execution_plan)

        if not is_valid:
            print(
                f"Attempt {attempt + 1} "
                f"failed plan validation: "
                f"{validation_reason}"
            )

            continue

        # Existing wait validation logic.
        actual_waits = sum(
            1
            for step in execution_plan["steps"]
                if step.get("action")
                in [
                    "wait_for_text",
                    "wait_for_element"
                ]
        )

        if actual_waits <= expected_waits:

            print(
                f"Valid plan found on attempt "
                f"{attempt + 1}"
            )

            break

        print(
            f"Attempt {attempt + 1} failed. "
            f"Expected <= {expected_waits} waits, "
            f"got {actual_waits}"
        )

    else:

        raise Exception(
            f"Unable to generate a valid plan "
            f"after {MAX_RETRIES} attempts"
        )

    execution_plan = normalize_execution_plan(
        execution_plan
    ) """

    execution_plan = {
        "steps": [
            {'action': 'navigate', 'value': 'https://nextgen-qa.iom.int/auth'},
            {'action': 'click', 'target': 'sign in with IOM account'},
            {'action': 'click', 'target': 'Case Management'},
            {'action': 'click', 'target': 'Case List'},
            {'action': 'type', 'target': 'Internal case number', 'value': 'IOM000000113'},
            {'action': 'click', 'target': 'search'},
            {'action': 'click', 'target': 'IOM000000113'},
            {'action': 'click', 'target': 'Assistances'},
            {'action': 'click', 'target': 'Add'},
            {'action': 'verify_element_disabled', 'target': 'Integration', 'element_type': 'button'},
            {'action': 'click', 'target': 'Movement'},
            {'action': 'select_option', 'target': 'Project id', 'value': 'RE0539'},
            {'action': 'select_option', 'target': 'Final Destination type', 'value': 'Air'},
            {'action': 'select_option', 'target': 'Final Destination', 'value': 'Toronto Pearson International Airport (YYZ)'},
            {'action': 'select_option', 'target': 'Implementing mission', 'value': '03TR - NSAC REPUBLIC OF TÜRKIYE'},
            {'action': 'click', 'target': 'Add', 'context': 'WBL'},
            {'action': 'select_option', 'target': 'Delivery Modality', 'value': 'Cash'},
            {'action': 'click', 'target': 'Apply to whole family group'},
            {'action': 'click', 'target': 'Add Assistance'}
        ]}

    print(
        "\nNormalized Execution Plan:\n"
    )

    for step in execution_plan["steps"]:
        print(step)

    steps = execution_plan["steps"]

    browser = BrowserManager()

    page = browser.start()

    executor = Executor(
        page,
        reporter,
        screenshot_manager,
        user_prompt
    )

    try:

        executor.execute_steps(
            steps
        )

    except Exception as e:

        reporter.add_step(
            "Executon Status",
            "FAILED",
            error=str(e)
        )

        raise

    finally:

        try:
            browser.stop()

        except Exception as e:
            print(
                f"Browser cleanup failed: {e}"
            )

        report_path = None
        html_report = None
        history_report = None

        try:
            report_path = reporter.save()

            print(
                f"\nJSON Report Generated:\n"
                f"{report_path}"
            )

        except Exception as e:
            print(
                f"JSON report generation failed: {e}"
            )

        if report_path:

            try:
                html_report = html_reporter.generate(
                    report_path
                )

                print(
                    f"\nHTML Report Generated:\n"
                    f"{html_report}"
                )

            except Exception as e:
                print(
                    f"HTML report generation failed: {e}"
                )

        try:
            history_report = history_reporter.generate()

            print(
                f"\nExecution History Report Generated:\n"
                f"{history_report}"
            )

        except Exception as e:
            print(
                f"History report generation failed: {e}"
            )

    os.system(
        f"open {html_report}"
    )


if __name__ == "__main__":
    main()