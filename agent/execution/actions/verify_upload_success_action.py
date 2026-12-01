from agent.execution.actions.base_action import BaseAction


class VerifyUploadSuccessAction(BaseAction):

    SUCCESS_MESSAGES = [
        "uploaded successfully",
        "upload successful",
        "upload completed",
        "successfully uploaded",
        "file uploaded",
        "document uploaded"
    ]

    def execute(self, step):

        start = self.start_timer()

        try:

            filename = step.target.strip()

            print("\nVERIFY UPLOAD SUCCESS")
            print("-" * 50)

            print(f"Filename: {filename}")

            timeout_ms = max(
                1,
                int(step.timeout)
            ) * 1000

            # -----------------------------------------
            # Wait for application success state
            # -----------------------------------------

            success = self.page.wait_for_function(
                """
                ({filename, messages}) => {

                    const normalize = value =>
                        (value || "")
                            .toLowerCase()
                            .replace(/\\s+/g, " ")
                            .trim();

                    const selectors = [
                        '[role="status"]',
                        '[role="alert"]',
                        '[data-state="success"]',
                        '[data-status="success"]',
                        '.toast-success',
                        '.alert-success',
                        '.notification-success'
                    ];

                    const elements = document.querySelectorAll(
                        selectors.join(",")
                    );

                    const expectedFilename =
                        normalize(filename);

                    return [...elements].some(element => {

                        const style =
                            window.getComputedStyle(element);

                        const rect =
                            element.getBoundingClientRect();

                        if (
                            style.display === "none" ||
                            style.visibility === "hidden" ||
                            rect.width === 0 ||
                            rect.height === 0
                        ) {
                            return false;
                        }

                        const text =
                            normalize(element.innerText);

                        const successMessage =
                            messages.some(message =>
                                text.includes(message)
                            );

                        const filenameMatched =
                            !expectedFilename ||
                            text.includes(expectedFilename);

                        return successMessage && filenameMatched;
                    });
                }
                """,
                arg={
                    "filename": filename,
                    "messages": self.SUCCESS_MESSAGES
                },
                timeout=timeout_ms
            )

            if not success:
                raise AssertionError(
                    "Upload success indication was not found."
                )

            self.report_success(
                start,
                step,
                actual="Application displayed an upload success indication",
                expected=f"Successful upload of '{filename}'"
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual="Upload success indication not confirmed",
                expected=f"Successful upload of '{step.target}'",
                error=ex
            )

            if not step.optional:
                raise