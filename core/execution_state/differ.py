from __future__ import annotations
from .models import Snapshot, PageDiff

class PageDiffer:
    """
    Compares two page snapshots and returns a PageDiff.
    """

    def compare(
        self,
        before: Snapshot,
        after: Snapshot
    ) -> PageDiff:

        return PageDiff(
            url_changed=before.url != after.url,
            title_changed=before.title != after.title,
            dom_changed=before.dom_hash != after.dom_hash,
            text_changed=before.visible_text != after.visible_text,
            element_count_changed=(
                before.element_count != after.element_count
            ),
            previous_url=before.url,
            current_url=after.url,
            previous_title=before.title,
            current_title=after.title,
            element_count_difference=(
                after.element_count -
                before.element_count
            )
        )