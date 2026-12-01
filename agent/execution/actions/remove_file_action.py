from agent.execution.actions.base_action import BaseAction


class RemoveFileAction(BaseAction):

    def execute(self, step):

        start = self.start_timer()

        try:

            filename = step.target.strip()

            if not filename:
                raise ValueError(
                    "Filename is required for remove_file."
                )

            print("\nREMOVE FILE")
            print("-" * 50)

            print(f"Filename: {filename}")
            print(f"Context : {step.context}")

            # -----------------------------------------
            # 1. Find attachment filename
            # -----------------------------------------

            filename_locator = self.page.get_by_text(
                filename,
                exact=True
            )

            if filename_locator.count() != 1:

                raise RuntimeError(
                    f"Expected one attachment named '{filename}', "
                    f"found {filename_locator.count()}."
                )

            # -----------------------------------------
            # 2. Find attachment container
            # -----------------------------------------

            attachment = filename_locator.locator(
                "xpath=ancestor::*["
                "contains(@class, 'attachment') or "
                "contains(@class, 'file-row') or "
                "contains(@class, 'document-row')"
                "][1]"
            )

            if attachment.count() != 1:

                raise RuntimeError(
                    "Unable to identify the attachment container "
                    f"for '{filename}'."
                )

            # -----------------------------------------
            # 3. Find remove control
            # -----------------------------------------

            remove_button = attachment.get_by_role(
                "button",
                name="Remove",
                exact=True
            )

            if remove_button.count() == 0:

                remove_button = attachment.get_by_role(
                    "button",
                    name="Delete",
                    exact=True
                )

            if remove_button.count() != 1:

                raise RuntimeError(
                    f"Unable to identify a unique remove button "
                    f"for '{filename}'."
                )

            # -----------------------------------------
            # 4. Click remove
            # -----------------------------------------

            remove_button.click(
                timeout=max(1, int(step.timeout)) * 1000
            )

            # -----------------------------------------
            # 5. Verify removal
            # -----------------------------------------

            filename_locator.wait_for(
                state="detached",
                timeout=max(1, int(step.timeout)) * 1000
            )

            self.report_success(
                start,
                step,
                actual=f"Removed attachment '{filename}'",
                expected=f"Attachment '{filename}' is removed"
            )

        except Exception as ex:

            self.report_failure(
                start,
                step,
                actual=f"Unable to remove '{step.target}'",
                expected=f"Remove attachment '{step.target}'",
                error=ex
            )

            if not step.optional:
                raise