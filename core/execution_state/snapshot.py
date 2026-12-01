from __future__ import annotations

import hashlib
import re

from playwright.sync_api import Page

from .models import (
    Snapshot,
    DOMElementSnapshot,
    KeyValueSnapshot,
    TableRowSnapshot,
)


class SnapshotBuilder:
    """
    Responsible for capturing the current state of a page.

    A snapshot is taken before and after every action
    and later compared by PageDiffer.
    """

    def capture(self, page: Page) -> Snapshot:

        html = page.content()

        visible_text = page.evaluate(
            """
            () => document.body ? document.body.innerText : ""
            """
        )

        element_count = page.locator("*").count()

        text_lines = self._normalize_text_lines(
            visible_text
        )

        elements = self._capture_elements(page)

        key_values = self._capture_key_values(
            page
        )

        table_rows = self._capture_table_rows(
            page
        )

        return Snapshot(
            url=page.url,
            title=page.title(),
            dom_hash=self._calculate_dom_hash(html),
            visible_text=visible_text,
            element_count=element_count,
            text_lines=text_lines,
            elements=elements,
            key_values=key_values,
            table_rows=table_rows,
        )

    # ==========================================================
    # TEXT
    # ==========================================================

    @staticmethod
    def _normalize_text_lines(
        text: str
    ) -> list[str]:

        if not text:
            return []

        lines = []

        for line in text.splitlines():

            line = re.sub(
                r"\s+",
                " ",
                line
            ).strip()

            if line:
                lines.append(line)

        return lines

    # ==========================================================
    # ELEMENTS
    # ==========================================================

    def _capture_elements(
        self,
        page: Page
    ) -> list[DOMElementSnapshot]:

        data = page.locator(
            """
            input,
            textarea,
            select,
            button,
            a,
            label,
            [role],
            [aria-label],
            [data-testid]
            """
        ).evaluate_all(
            """
            elements => elements
                .filter(el => {
                    const style =
                        window.getComputedStyle(el);

                    const rect =
                        el.getBoundingClientRect();

                    return (
                        style.display !== 'none' &&
                        style.visibility !== 'hidden' &&
                        rect.width > 0 &&
                        rect.height > 0
                    );
                })
                .map(el => ({
                    tag: el.tagName.toLowerCase(),

                    text: (
                        el.innerText ||
                        el.textContent ||
                        ''
                    ).trim(),

                    role:
                        el.getAttribute('role') || '',

                    aria_label:
                        el.getAttribute('aria-label') || '',

                    name:
                        el.getAttribute('name') || '',

                    id:
                        el.id || '',

                    value:
                        el.value !== undefined
                            ? String(el.value)
                            : '',

                    placeholder:
                        el.getAttribute('placeholder') || '',

                    test_id:
                        el.getAttribute(
                            'data-testid'
                        ) || '',

                    selector_hint:
                        el.getAttribute(
                            'data-testid'
                        ) ||
                        el.id ||
                        el.getAttribute(
                            'name'
                        ) ||
                        ''
                }))
            """
        )

        return [
            DOMElementSnapshot(
                tag=item["tag"],
                text=item["text"],
                role=item["role"],
                aria_label=item["aria_label"],
                name=item["name"],
                id=item["id"],
                value=item["value"],
                placeholder=item["placeholder"],
                test_id=item["test_id"],
                selector_hint=item["selector_hint"],
            )
            for item in data
        ]

    # ==========================================================
    # KEY / VALUE
    # ==========================================================

    def _capture_key_values(
        self,
        page: Page
    ) -> list[KeyValueSnapshot]:

        data = page.evaluate(
            """
            () => {

                const results = [];

                const clean = value =>
                    (value || '')
                        .replace(/\\\\s+/g, ' ')
                        .trim();

                const add = (
                    label,
                    value,
                    source
                ) => {

                    label = clean(label);
                    value = clean(value);

                    if (
                        label &&
                        value &&
                        label !== value
                    ) {
                        results.push({
                            label,
                            value,
                            source
                        });
                    }
                };

                // ------------------------------------------
                // LABEL -> CONTROL
                // ------------------------------------------

                document
                    .querySelectorAll('label')
                    .forEach(label => {

                        const text =
                            clean(label.innerText);

                        if (!text) {
                            return;
                        }

                        const forId =
                            label.htmlFor;

                        if (forId) {

                            const control =
                                document.getElementById(
                                    forId
                                );

                            if (control) {

                                const value =
                                    control.value ||
                                    control.innerText ||
                                    control.textContent;

                                add(
                                    text,
                                    value,
                                    'label_control'
                                );
                            }
                        }
                    });

                // ------------------------------------------
                // ARIA LABEL -> VALUE
                // ------------------------------------------

                document
                    .querySelectorAll('[aria-label]')
                    .forEach(el => {

                        const label =
                            clean(
                                el.getAttribute(
                                    'aria-label'
                                )
                            );

                        const value =
                            clean(
                                el.value !== undefined
                                    ? el.value
                                    : el.innerText
                            );

                        add(
                            label,
                            value,
                            'aria_label'
                        );
                    });

                // ------------------------------------------
                // COMMON KEY/VALUE CONTAINERS
                // ------------------------------------------

                const selectors = [
                    '[class*="label"]',
                    '[class*="Label"]',
                    '[class*="field"]',
                    '[class*="Field"]',
                    '[class*="detail"]',
                    '[class*="Detail"]',
                    '[class*="value"]',
                    '[class*="Value"]'
                ];

                selectors.forEach(selector => {

                    document
                        .querySelectorAll(selector)
                        .forEach(el => {

                            const children =
                                Array.from(
                                    el.children
                                );

                            if (
                                children.length !== 2
                            ) {
                                return;
                            }

                            const label =
                                clean(
                                    children[0].innerText
                                );

                            const value =
                                clean(
                                    children[1].innerText
                                );

                            add(
                                label,
                                value,
                                'container'
                            );
                        });
                });

                return results;
            }
            """
        )

        return [
            KeyValueSnapshot(
                label=item["label"],
                value=item["value"],
                source=item["source"]
            )
            for item in data
        ]

    # ==========================================================
    # TABLES
    # ==========================================================

    def _capture_table_rows(
        self,
        page: Page
    ) -> list[TableRowSnapshot]:

        data = page.evaluate(
            """
            () => {

                const results = [];

                document
                    .querySelectorAll('table')
                    .forEach(
                        (table, tableIndex) => {

                            const headers =
                                Array.from(
                                    table.querySelectorAll(
                                        'thead th'
                                    )
                                )
                                .map(
                                    th =>
                                        (
                                            th.innerText ||
                                            ''
                                        )
                                        .replace(
                                            /\\\\s+/g,
                                            ' '
                                        )
                                        .trim()
                                );

                            table
                                .querySelectorAll(
                                    'tbody tr'
                                )
                                .forEach(row => {

                                    const values =
                                        Array.from(
                                            row.querySelectorAll(
                                                'td'
                                            )
                                        )
                                        .map(
                                            td =>
                                                (
                                                    td.innerText ||
                                                    ''
                                                )
                                                .replace(
                                                    /\\\\s+/g,
                                                    ' '
                                                )
                                                .trim()
                                        );

                                    if (
                                        values.length
                                    ) {
                                        results.push({
                                            table_index:
                                                tableIndex,

                                            headers,

                                            values
                                        });
                                    }
                                });
                        }
                    );

                return results;
            }
            """
        )

        return [
            TableRowSnapshot(
                table_index=item["table_index"],
                headers=item["headers"],
                values=item["values"]
            )
            for item in data
        ]

    # ==========================================================
    # HASH
    # ==========================================================

    @staticmethod
    def _calculate_dom_hash(
        html: str
    ) -> str:

        return hashlib.md5(
            html.encode("utf-8")
        ).hexdigest()