from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from agent.execution.actions.base_action import BaseAction
from agent.execution.file_resolver import FileResolver


class UploadFileAction(BaseAction):

    def __init__(self, context):
        super().__init__(context)

        self.file_resolver = FileResolver(
            test_data_dir="test_data"
        )

    # ==========================================================
    # Execute Upload
    # ==========================================================

    def execute(self, step):

        start = self.start_timer()

        try:

            print("\n" + "=" * 60)
            print("FILE UPLOAD ACTION")
            print("=" * 60)

            print(f"Target : {step.target}")
            print(f"Context: {step.context}")
            print(f"Files  : {step.value}")

            # ----------------------------------------------
            # 1. Validate upload method
            # ----------------------------------------------

            upload_method = getattr(
                step,
                "upload_method",
                "input"
            )

            if upload_method != "input":
                raise ValueError(
                    f"Upload method '{upload_method}' "
                    "is not handled by the native file-input strategy."
                )

            if getattr(step, "replace", False):
                raise ValueError(
                    "Replacement requires an explicit replacement strategy."
                )

            # ----------------------------------------------
            # 2. Resolve file paths
            # ----------------------------------------------

            resolved_files = self.file_resolver.resolve(
                step.value
            )

            if isinstance(resolved_files, str):
                resolved_files = [resolved_files]

            print("\nResolved files:")

            for file_path in resolved_files:
                print(f"  {file_path}")

            # ----------------------------------------------
            # 3. Observe file inputs
            # ----------------------------------------------

            file_inputs = (
                self.observer.get_file_input_elements()
            )

            print(
                f"\nFile inputs found: {len(file_inputs)}"
            )

            if not file_inputs:
                raise RuntimeError(
                    "No HTML file inputs were found."
                )

            # ----------------------------------------------
            # 4. Resolve correct file input
            # ----------------------------------------------

            matched_element = (
                self.resolver.find_best_file_input(
                    elements=file_inputs,
                    intent=step.target,
                    context=step.context
                )
            )

            if not matched_element:
                raise RuntimeError(
                    "Unable to identify the requested "
                    f"file input. Target='{step.target}', "
                    f"Context='{step.context}'"
                )

            print("\nMatched file input:")
            print(matched_element)

            # ----------------------------------------------
            # 5. Validate input capabilities
            # ----------------------------------------------

            if matched_element.get("disabled"):
                raise RuntimeError(
                    "The selected file input is disabled."
                )

            if (
                len(resolved_files) > 1
                and not matched_element.get("multiple")
            ):
                raise ValueError(
                    "Multiple files were requested, "
                    "but the selected file input does "
                    "not support multiple files."
                )

            # ----------------------------------------------
            # 6. Construct Playwright locator
            # ----------------------------------------------

            locator = self.get_file_input_locator(
                matched_element
            )

            # ----------------------------------------------
            # 7. Upload files
            # ----------------------------------------------

            timeout_ms = max(
                1,
                int(step.timeout)
            ) * 1000

            print("\nUploading files...")

            actual_files = self.set_input_files_and_capture(
                locator=locator,
                resolved_files=resolved_files,
                timeout_ms=timeout_ms
            )

            expected_files = [
                Path(file_path).name
                for file_path in resolved_files
            ]

            if actual_files != expected_files:
                raise AssertionError(
                    "File selection verification failed. "
                    f"Expected={expected_files}, "
                    f"Actual={actual_files}"
                )

            print(
                f"\nSelected files: {actual_files}"
            )

            # ----------------------------------------------
            # 9. Report success
            # ----------------------------------------------

            self.report_success(
                start,
                step,
                actual=(
                    "Selected files: "
                    + ", ".join(actual_files)
                ),
                expected=(
                    "Select files: "
                    + ", ".join(expected_files)
                )
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=(
                    f"Unable to upload files: {step.value}"
                ),
                expected=(
                    f"Upload files using '{step.target}'"
                ),
                error=ex
            )

            if not step.optional:
                raise

    # ==========================================================
    # Construct File Input Locator
    # ==========================================================
    def get_file_input_locator(self, element):

        page = self.page

        candidates = []

        test_id = element.get("testId")
        element_id = element.get("id")
        element_name = element.get("name")

        if test_id:
            candidates.append(
                (
                    "data-testid",
                    page.get_by_test_id(test_id)
                )
            )

        if element_id:
            candidates.append(
                (
                    "id",
                    page.locator(
                        f'input[type="file"][id="{self.escape_css_value(element_id)}"]'
                    )
                )
            )

        if element_name:
            candidates.append(
                (
                    "name",
                    page.locator(
                        f'input[type="file"][name="{self.escape_css_value(element_name)}"]'
                    )
                )
            )

        for description, locator in candidates:

            if locator.count() == 1 and self.is_file_input(locator):

                print(
                    f"Resolved file input using {description}"
                )

                return locator

        # The observer index is a fallback only.
        # It is safe only if the DOM has not changed
        # and the input still matches its observed metadata.

        index = element.get("index")

        if index is not None:

            locator = page.locator(
                'input[type="file"]'
            ).nth(index)

            if locator.count() == 1 and self.is_file_input(locator):

                current_metadata = locator.evaluate(
                    """
                    element => ({
                        id: element.id || "",
                        name: element.name || "",
                        testId: element.getAttribute("data-testid") || "",
                        accept: element.getAttribute("accept") || "",
                        multiple: element.multiple
                    })
                    """
                )

                expected_metadata = {
                    "id": element.get("id", ""),
                    "name": element.get("name", ""),
                    "testId": element.get("testId", ""),
                    "accept": element.get("accept", ""),
                    "multiple": element.get("multiple", False)
                }

                if current_metadata == expected_metadata:

                    print(
                        "Resolved file input using observer index"
                    )

                    return locator

        raise RuntimeError(
            "Unable to construct a valid file input locator."
        )

    # ==========================================================
    # Locator Helpers
    # ==========================================================

    @staticmethod
    def escape_css_value(value):

        return (
            str(value)
            .replace("\\", "\\\\")
            .replace('"', '\\"')
        )

    @staticmethod
    def is_file_input(locator):

        if locator.count() != 1:
            return False

        return locator.evaluate(
            """
            element =>
                element.tagName.toLowerCase() === "input"
                && element.type === "file"
            """
        )

    def set_input_files_and_capture(self, locator, resolved_files, timeout_ms):
        """
        Select files and capture their names during the change event.

        Works even if the application removes the file input
        immediately after processing the selection.
        """

        import uuid

        capture_id = str(uuid.uuid4())

        # Register before uploading.
        locator.evaluate(
            """
            (element, captureId) => {

                window.__aiUploadCaptures ??= {};

                window.__aiUploadCaptures[captureId] = null;

                element.addEventListener(
                    "change",
                    event => {

                        window.__aiUploadCaptures[captureId] = {
                            filenames: Array.from(
                                event.target.files || []
                            ).map(file => file.name)
                        };

                    },
                    {
                        once: true,
                        capture: true
                    }
                );
            }
            """,
            capture_id
        )

        try:
            locator.set_input_files(
                resolved_files,
                timeout=timeout_ms
            )

            capture = self.page.evaluate(
                """
                captureId =>
                    window.__aiUploadCaptures?.[captureId] || null
                """,
                capture_id
            )

            if capture is None:
                raise AssertionError(
                    "File selection change event was not captured."
                )

            actual_files = capture["filenames"]

            expected_files = [
                Path(file_path).name
                for file_path in resolved_files
            ]

            if actual_files != expected_files:
                raise AssertionError(
                    "File selection verification failed. "
                    f"Expected={expected_files}, "
                    f"Actual={actual_files}"
                )

            return actual_files

        finally:
            try:
                self.page.evaluate(
                    """
                    captureId => {
                        if (window.__aiUploadCaptures) {
                            delete window.__aiUploadCaptures[captureId];
                        }
                    }
                    """,
                    capture_id
                )
            except Exception:
                pass