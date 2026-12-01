class AttachmentLocator:

    def __init__(self, page):
        self.page = page

    def find_filename(self, filename, context=None):

        if not filename:
            raise ValueError(
                "Attachment filename cannot be empty."
            )

        locator = self.page.get_by_text(
            filename,
            exact=True
        )

        if context:

            context_locator = self.page.get_by_text(
                context,
                exact=True
            )

            if context_locator.count() != 1:

                raise RuntimeError(
                    f"Unable to identify unique context '{context}'."
                )

            # Use the nearest section or dialog containing
            # the requested context.
            container = context_locator.locator(
                "xpath=ancestor::*["
                "self::section or "
                "self::article or "
                "@role='dialog' or "
                "contains(@class, 'card')"
                "][1]"
            )

            if container.count() != 1:

                raise RuntimeError(
                    f"Unable to resolve attachment context '{context}'."
                )

            locator = container.get_by_text(
                filename,
                exact=True
            )

        if locator.count() != 1:

            raise RuntimeError(
                f"Expected one attachment '{filename}', "
                f"found {locator.count()}."
            )

        return locator