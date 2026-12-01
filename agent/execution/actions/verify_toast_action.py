from agent.execution.actions.base_action import BaseAction
import unicodedata

class VerifyToastAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        expected = (
            step.display_target
            or ""
        ).strip()

        observer = self.transient_ui_observer

        events = (
            observer.get_recent_events()
        )

        matched_event = None

        events = sorted(
            observer.get_recent_events(),
            key=lambda event: event.get("timestamp") or 0,
            reverse=True
        )

        for event in events:

            if event.get("type") != "toast":

                continue

            actual = (
                event.get("text")
                or ""
            ).strip()

            print(f"Expected: {expected}")
            print(f"Actual: {actual}")

            if normalize_toast_text(expected) in normalize_toast_text(actual):
                matched_event = event
                break

        if matched_event:

            actual = (
                matched_event.get("text")
                or ""
            )

            self.report_success(
                start,
                step,
                actual=f"Found toast: {actual}",
                expected=(
                    f"Toast '{expected}' "
                    "should be displayed"
                )
            )

            return

        self.report_failure(
            start,
            step,
            actual="Toast not found",
            expected=(
                f"Toast '{expected}' "
                "should be displayed"
            ),
            error="Toast verification failed"
        )

        raise AssertionError(
            f"Unable to find toast '{expected}'"
        )

    import unicodedata

def normalize_toast_text(value):
    value = unicodedata.normalize("NFKC", value or "")

    return (
        value.replace("\u201c", '"')  # Left double quote “
        .replace("\u201d", '"')       # Right double quote ”
        .replace("\u2018", "'")       # Left single quote ‘
        .replace("\u2019", "'")       # Right single quote ’
        .casefold()                  # Case-insensitive comparison
    )