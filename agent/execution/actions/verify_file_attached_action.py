from pathlib import Path

from agent.execution.actions.base_action import BaseAction


class VerifyFileAttachedAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        try:

            filename = Path(step.target).name

            if not filename:
                raise ValueError(
                    "Filename is required for attachment verification."
                )

            print("\nVERIFY FILE ATTACHED")
            print("-" * 50)

            print(f"Filename: {filename}")
            print(f"Context : {step.context}")

            # -----------------------------------------
            # 1. Check native file inputs
            # -----------------------------------------

            input_matches = self.page.locator(
                'input[type="file"]'
            ).evaluate_all(
                """
                (elements, filename) => {

                    return elements
                        .filter(element => {

                            return Array.from(
                                element.files || []
                            ).some(
                                file => file.name === filename
                            );

                        })
                        .length;
                }
                """,
                filename
            )

            # -----------------------------------------
            # 2. Check visible attachment text
            # -----------------------------------------

            displayed = self.page.evaluate(
                """
                filename => {

                    const normalize = value =>
                        (value || "").trim();

                    const elements = document.querySelectorAll(
                        'span, a, li, td, p, div'
                    );

                    return [...elements].some(element => {

                        const rect =
                            element.getBoundingClientRect();

                        const style =
                            window.getComputedStyle(element);

                        const visible =
                            rect.width > 0 &&
                            rect.height > 0 &&
                            style.display !== "none" &&
                            style.visibility !== "hidden";

                        if (!visible) {
                            return false;
                        }

                        // Direct text avoids matching an entire
                        // page container containing the filename.
                        const directText = [...element.childNodes]
                            .filter(
                                node => node.nodeType === Node.TEXT_NODE
                            )
                            .map(node => node.textContent)
                            .join(" ");

                        return normalize(directText) === filename;
                    });
                }
                """,
                filename
            )

            if not input_matches and not displayed:

                raise AssertionError(
                    f"File '{filename}' is not attached."
                )

            actual = (
                f"File '{filename}' found in "
                + (
                    "native file input"
                    if input_matches
                    else "attachment display"
                )
            )

            self.report_success(
                start,
                step,
                actual=actual,
                expected=f"File '{filename}' is attached"
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=f"Attachment verification failed: {step.target}",
                expected=f"File '{step.target}' is attached",
                error=ex
            )

            if not step.optional:
                raise