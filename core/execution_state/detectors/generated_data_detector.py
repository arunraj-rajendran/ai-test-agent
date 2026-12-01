from __future__ import annotations

import re
from urllib.parse import urlparse, parse_qs

from core.execution_state.models import (
    GeneratedData,
    GeneratedDataState,
)


class GeneratedDataDetector:
    """
    Detects identifiers and values generated/exposed by the
    application after an action.

    Detection strategies:

    1. Semantic label/value detection
    2. Newly appearing text
    3. URL/query/path detection
    4. Generic identifier pattern detection
    """

    state_field = "generated_data"

    # ---------------------------------------------------------
    # Semantic labels
    # ---------------------------------------------------------

    LABEL_PATTERNS = {

        "individual_id": [
            r"\bindividual\s+id\b",
            r"\bindividual\s+number\b",
        ],

        "application_id": [
            r"\bapplication\s+id\b",
            r"\bapplication\s+number\b",
        ],

        "registration_number": [
            r"\bregistration\s+(?:id|number|no)\b",
            r"\bregistration\s+reference\b",
        ],

        "reference_number": [
            r"\breference\s+(?:id|number|no)\b",
            r"\bref(?:erence)?\s*(?:id|number|no)\b",
        ],

        "case_number": [
            r"\bcase\s+(?:id|number|no)\b",
        ],

        "booking_number": [
            r"\bbooking\s+(?:id|number|no)\b",
            r"\breservation\s+(?:id|number|no)\b",
        ],

        "transaction_id": [
            r"\btransaction\s+(?:id|number|no)\b",
        ],

        "movement_id": [
            r"\bmovement\s+(?:id|number|no)\b",
        ],

        "record_id": [
            r"\brecord\s+(?:id|number|no)\b",
        ],

        "order_id": [
            r"\border\s+(?:id|number|no)\b",
        ],

        "request_id": [
            r"\brequest\s+(?:id|number|no)\b",
        ],

        "confirmation_number": [
            r"\bconfirmation\s+(?:id|number|no)\b",
        ],
    }

    # ---------------------------------------------------------
    # Generic labels
    # ---------------------------------------------------------

    GENERIC_ID_LABELS = [
        r"\bid\b",
        r"\bnumber\b",
        r"\bno\.?\b",
        r"\breference\b",
        r"\bidentifier\b",
    ]

    # ---------------------------------------------------------
    # Identifier patterns
    # ---------------------------------------------------------

    IDENTIFIER_PATTERNS = [

        # PREFIX-12345
        re.compile(
            r"\b[A-Z]{2,10}[-/][A-Z0-9]{2,20}\b",
            re.IGNORECASE
        ),

        # ABC12345
        re.compile(
            r"\b[A-Z]{2,8}\d{3,20}\b",
            re.IGNORECASE
        ),

        # 123456
        re.compile(
            r"\b\d{4,20}\b"
        ),

    ]

    # ---------------------------------------------------------
    # Main detector
    # ---------------------------------------------------------

    def detect(self, context) -> GeneratedDataState:

        result = GeneratedDataState()

        if not context.diff or not context.diff.has_changes:
            return result

        candidates = []

        # -----------------------------------------------------
        # 1. Structured DOM key/value detection
        # -----------------------------------------------------
        candidates.extend(
            self._detect_structured_key_values(
                context
            )
        )

        # -----------------------------------------------------
        # 2. Newly appearing table rows
        # -----------------------------------------------------
        candidates.extend(
            self._detect_new_table_data(
                context
            )
        )

        # -----------------------------------------------------
        # 3. Existing text detection
        # -----------------------------------------------------
        candidates.extend(
            self._detect_label_values(
                context
            )
        )

        candidates.extend(
            self._detect_new_text(
                context
            )
        )

        # -----------------------------------------------------
        # 4. URL
        # -----------------------------------------------------
        if context.diff.url_changed:
            candidates.extend(
                self._detect_url(
                    context.before.url,
                    context.after.url
                )
            )
        
        # -----------------------------------------------------
        # 5. Label/value detection
        # -----------------------------------------------------

        candidates.extend(
            self._detect_label_values(
                context
            )
        )

        # -----------------------------------------------------
        # 6. Newly appearing text
        # -----------------------------------------------------

        candidates.extend(
            self._detect_new_text(
                context
            )
        )

        # -----------------------------------------------------
        # 7. URL detection
        # -----------------------------------------------------

        if context.diff.url_changed:

            candidates.extend(
                self._detect_url(
                    context.before.url,
                    context.after.url
                )
            )

        # -----------------------------------------------------
        # Deduplicate
        # -----------------------------------------------------

        candidates = self._deduplicate(
            candidates
        )

        # -----------------------------------------------------
        # Sort by confidence
        # -----------------------------------------------------

        candidates.sort(
            key=lambda x: x.confidence,
            reverse=True
        )

        if candidates:
            result.found = True
            result.items = candidates

        return result


    # =========================================================
    # STRUCTURED KEY/VALUE DETECTION
    # =========================================================

    def _detect_structured_key_values(
        self,
        context
    ):

        results = []

        before_values = {
            (
                item.label.strip().lower(),
                item.value.strip()
            )
            for item in context.before.key_values
        }

        for item in context.after.key_values:

            label = item.label.strip()
            value = item.value.strip()

            if not label or not value:
                continue

            key = (
                label.lower(),
                value
            )

            if key in before_values:
                continue

            data_type, confidence = (
                self._classify_label(label)
            )

            if not data_type:
                continue

            if not self._looks_like_identifier(
                value
            ):
                continue

            results.append(
                GeneratedData(
                    value=value,
                    data_type=data_type,
                    source=f"dom_{item.source}",
                    label=label,
                    confidence=min(
                        confidence + 0.01,
                        0.99
                    )
                )
            )

        return results


    # =========================================================
    # NEW TABLE DATA DETECTION
    # =========================================================

    def _detect_new_table_data(
        self,
        context
    ):

        results = []

        before_rows = {
            tuple(row.values)
            for row in context.before.table_rows
        }

        for row in context.after.table_rows:

            row_key = tuple(row.values)

            if row_key in before_rows:
                continue

            for index, value in enumerate(
                row.values
            ):

                if not value:
                    continue

                label = ""

                if (
                    index < len(row.headers)
                ):
                    label = row.headers[index]

                data_type, confidence = (
                    self._classify_label(label)
                )

                if (
                    not data_type
                    and not self._looks_like_identifier(
                        value
                    )
                ):
                    continue

                if not data_type:
                    data_type = (
                        "generated_identifier"
                    )

                if confidence == 0:
                    confidence = 0.75

                results.append(
                    GeneratedData(
                        value=value,
                        data_type=data_type,
                        source="new_table_row",
                        label=label,
                        confidence=confidence
                    )
                )

        return results

    # =========================================================
    # LABEL / VALUE
    # =========================================================

    def _detect_label_values(self, context):

        results = []

        lines = context.after.text_lines

        for index, line in enumerate(lines):

            label, value = self._split_label_value(
                line
            )

            if not label or not value:

                # Try next-line format:
                # Individual ID
                # IND-12345

                if index + 1 < len(lines):

                    label_candidate = line.strip()
                    value_candidate = lines[index + 1].strip()

                    if self._looks_like_label(
                        label_candidate
                    ) and self._looks_like_identifier(
                        value_candidate
                    ):

                        label = label_candidate
                        value = value_candidate

                if not label or not value:
                    continue

            data_type, confidence = self._classify_label(
                label
            )

            if not data_type:
                continue

            if not self._looks_like_identifier(value):
                continue

            # Strong requirement:
            # value must not have existed before.
            if self._value_existed_before(
                value,
                context.before
            ):
                continue

            results.append(
                GeneratedData(
                    value=value,
                    data_type=data_type,
                    source="label_value",
                    label=label,
                    confidence=confidence
                )
            )

        return results

    # =========================================================
    # LABEL SPLITTING
    # =========================================================

    def _split_label_value(self, line):

        separators = [
            ":",
            " - ",
            " – ",
            "=",
        ]

        for separator in separators:

            if separator not in line:
                continue

            left, right = line.split(
                separator,
                1
            )

            left = left.strip()
            right = right.strip()

            if left and right:
                return left, right

        return None, None

    # =========================================================
    # CLASSIFY LABEL
    # =========================================================

    def _classify_label(self, label):

        normalized = re.sub(
            r"\s+",
            " ",
            label.lower().strip()
        )

        # Specific labels first
        for data_type, patterns in self.LABEL_PATTERNS.items():

            for pattern in patterns:

                if re.search(
                    pattern,
                    normalized,
                    re.IGNORECASE
                ):

                    return data_type, 0.98

        # Generic labels
        for pattern in self.GENERIC_ID_LABELS:

            if re.search(
                pattern,
                normalized,
                re.IGNORECASE
            ):

                return "generated_identifier", 0.80

        return None, 0.0

    # =========================================================
    # NEW TEXT
    # =========================================================

    def _detect_new_text(self, context):

        results = []

        before_lines = set(
            self._normalize_lines(
                context.before.text_lines
            )
        )

        after_lines = self._normalize_lines(
            context.after.text_lines
        )

        for line in after_lines:

            if line in before_lines:
                continue

            # Check if this line contains a semantic label.
            label, value = self._split_label_value(
                line
            )

            if label and value:

                data_type, confidence = (
                    self._classify_label(label)
                )

                if (
                    data_type
                    and self._looks_like_identifier(value)
                ):

                    results.append(
                        GeneratedData(
                            value=value,
                            data_type=data_type,
                            source="new_text",
                            label=label,
                            confidence=min(
                                confidence,
                                0.94
                            )
                        )
                    )

                continue

            # Look for identifiers embedded in text.
            for pattern in self.IDENTIFIER_PATTERNS:

                matches = pattern.findall(line)

                for value in matches:

                    if self._value_existed_before(
                        value,
                        context.before
                    ):
                        continue

                    results.append(
                        GeneratedData(
                            value=value,
                            data_type="generated_identifier",
                            source="new_text",
                            label="",
                            confidence=0.65
                        )
                    )

        return results

    # =========================================================
    # URL
    # =========================================================

    def _detect_url(self, before_url, after_url):

        results = []

        parsed = urlparse(after_url)

        # Query parameters
        query = parse_qs(
            parsed.query
        )

        for key, values in query.items():

            key_normalized = key.lower()

            if not any(
                token in key_normalized
                for token in [
                    "id",
                    "number",
                    "reference",
                    "ref",
                    "case",
                    "booking",
                    "record",
                    "movement",
                ]
            ):
                continue

            for value in values:

                if not value:
                    continue

                results.append(
                    GeneratedData(
                        value=value,
                        data_type=self._classify_url_key(
                            key
                        ),
                        source="url_query",
                        label=key,
                        confidence=0.88
                    )
                )

        # Path segments
        before_path = urlparse(
            before_url
        ).path.split("/")

        after_path = parsed.path.split("/")

        new_segments = [
            segment
            for segment in after_path
            if segment
            and segment not in before_path
        ]

        for segment in new_segments:

            if self._looks_like_identifier(
                segment
            ):

                results.append(
                    GeneratedData(
                        value=segment,
                        data_type="generated_identifier",
                        source="url_path",
                        label="URL",
                        confidence=0.75
                    )
                )

        return results

    # =========================================================
    # URL KEY CLASSIFICATION
    # =========================================================

    def _classify_url_key(self, key):

        key = key.lower()

        mappings = [
            ("individual", "individual_id"),
            ("application", "application_id"),
            ("registration", "registration_number"),
            ("booking", "booking_number"),
            ("movement", "movement_id"),
            ("transaction", "transaction_id"),
            ("case", "case_number"),
            ("reference", "reference_number"),
            ("ref", "reference_number"),
            ("order", "order_id"),
            ("request", "request_id"),
        ]

        for token, data_type in mappings:

            if token in key:
                return data_type

        return "generated_identifier"

    # =========================================================
    # IDENTIFIER CHECK
    # =========================================================

    def _looks_like_identifier(self, value):

        if not value:
            return False

        value = value.strip()

        # Too long to be a normal generated identifier.
        if len(value) > 100:
            return False

        # Ignore ordinary words.
        if re.fullmatch(
            r"[A-Za-z\s]+",
            value
        ):
            return False

        # Explicit identifier patterns
        for pattern in self.IDENTIFIER_PATTERNS:

            if pattern.search(value):
                return True

        return False

    # =========================================================
    # BEFORE VALUE CHECK
    # =========================================================

    def _value_existed_before(
        self,
        value,
        before
    ):

        if not value:
            return True

        return value in before.visible_text

    # =========================================================
    # NORMALIZATION
    # =========================================================

    def _normalize_lines(self, lines):

        normalized = []

        for line in lines:

            line = re.sub(
                r"\s+",
                " ",
                line.strip()
            )

            if line:
                normalized.append(line)

        return normalized

    # =========================================================
    # DEDUPLICATION
    # =========================================================

    def _deduplicate(self, candidates):

        unique = {}

        for candidate in candidates:

            key = (
                candidate.data_type,
                candidate.value,
                candidate.label
            )

            existing = unique.get(key)

            if existing is None:

                unique[key] = candidate

            elif candidate.confidence > existing.confidence:

                unique[key] = candidate

        return list(
            unique.values()
        )

    # =========================================================
    # GENERIC LABEL CHECK
    # =========================================================

    def _looks_like_label(self, text):

        if not text:
            return False

        normalized = text.lower().strip()

        data_type, _ = self._classify_label(
            normalized
        )

        return data_type is not None