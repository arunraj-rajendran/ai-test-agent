import pprint
import re
from difflib import SequenceMatcher


class TableMatcher:

    # Common UI prefixes that shouldn't block a semantic hit
    NOISE_WORDS = {
        "manage",
        "managee",
        "list",
        "of",
        "all",
        "the",
        "view",
        "my",
        "your",
        "table",
        "grid",
    }

    @staticmethod
    def normalize(value):
        text = str(value or "").lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return " ".join(text.split())

    @classmethod
    def normalize_relaxed(cls, value):
        """Normalize + light singularization for semantic compare."""
        words = []
        for word in cls.normalize(value).split():
            if word.endswith("ies") and len(word) > 4:
                word = word[:-3] + "y"
            elif word.endswith("ses") and len(word) > 4:
                word = word[:-2]
            elif word.endswith("s") and len(word) > 3:
                word = word[:-1]
            words.append(word)
        return " ".join(words)

    @classmethod
    def contains_phrase(cls, source, target):
        """True if every target word appears in source (order-independent)."""
        if not source or not target:
            return False

        source_words = set(cls.normalize_relaxed(source).split())
        target_words = cls.normalize_relaxed(target).split()
        if not target_words:
            return False

        return all(word in source_words for word in target_words)

    @classmethod
    def fuzzy_ratio(cls, source, target):
        source = cls.normalize_relaxed(source)
        target = cls.normalize_relaxed(target)
        if not source or not target:
            return 0.0
        return SequenceMatcher(None, source, target).ratio()

    @classmethod
    def table_name_score(cls, actual_name, expected_name):
        """
        Score how well a DOM table name matches the expected name.

        Examples that should match:
          expected="Users", actual="Manage Users"
          expected="User",  actual="Users"
        """
        actual = cls.normalize(actual_name)
        expected = cls.normalize(expected_name)
        if not actual or not expected:
            return 0

        actual_relaxed = cls.normalize_relaxed(actual_name)
        expected_relaxed = cls.normalize_relaxed(expected_name)

        # Exact
        if actual == expected or actual_relaxed == expected_relaxed:
            return 100

        # Phrase containment: "Users" inside "Manage Users"
        if cls.contains_phrase(actual_name, expected_name):
            expected_words = expected_relaxed.split()
            actual_words = actual_relaxed.split()
            extra = [
                w for w in actual_words
                if w not in expected_words
                and w not in cls.NOISE_WORDS
            ]
            # Prefer tighter matches; noise words like "manage" don't penalize
            return 90 - min(len(extra) * 5, 20)

        # Reverse containment: expected is longer than actual
        if cls.contains_phrase(expected_name, actual_name):
            return 70

        # Fuzzy fallback for near-misses
        ratio = cls.fuzzy_ratio(actual_name, expected_name)
        if ratio >= 0.72:
            return int(ratio * 60)

        return 0

    @classmethod
    def table_name_matches(
        cls,
        actual_name,
        expected_name
    ):
        score = cls.table_name_score(
            actual_name,
            expected_name
        )
        print(
            f"TABLE NAME MATCH: "
            f"actual='{actual_name}' "
            f"expected='{expected_name}' "
            f"score={score}"
        )
        return score > 0

    @classmethod
    def values_exact_match(cls, actual_value, expected_value):
        """
        Exact cell-value match (case/whitespace insensitive only).
        No phrase / fuzzy / singularization — unlike table names.
        """
        return (
            str(actual_value or "").strip().lower()
            ==
            str(expected_value or "").strip().lower()
        )

    @classmethod
    def normalize_column(cls, name):
        """
        Compact column header for semantic compare.
        'User name' / 'user_name' / 'Username' -> 'username'
        """
        return re.sub(
            r"[^a-z0-9]",
            "",
            str(name or "").lower()
        )

    @classmethod
    def column_name_score(cls, actual_column, expected_column):
        actual = str(actual_column or "").strip().lower()
        expected = str(expected_column or "").strip().lower()
        if not actual or not expected:
            return 0

        if actual == expected:
            return 100

        actual_compact = cls.normalize_column(actual_column)
        expected_compact = cls.normalize_column(expected_column)
        if actual_compact and actual_compact == expected_compact:
            return 95

        # Phrase containment on word tokens: "User Name" vs "Name"
        if cls.contains_phrase(actual_column, expected_column):
            return 80
        if cls.contains_phrase(expected_column, actual_column):
            return 70

        ratio = cls.fuzzy_ratio(actual_column, expected_column)
        if ratio >= 0.85:
            return int(ratio * 60)

        return 0

    @classmethod
    def find_cell_value(cls, actual_cells, column):
        """
        Resolve a column from the row's cells.

        Matches headers semantically so 'Username' finds 'User name'.
        Extra columns in the row are ignored by callers.
        """
        if not isinstance(actual_cells, dict):
            return None, False

        if column in actual_cells:
            return actual_cells[column], True

        best_key = None
        best_score = 0

        for actual_key, value in actual_cells.items():
            score = cls.column_name_score(actual_key, column)
            if score > best_score:
                best_score = score
                best_key = actual_key

        if best_score > 0:
            print(
                f"COLUMN MATCH: "
                f"expected='{column}' "
                f"actual='{best_key}' "
                f"score={best_score}"
            )
            return actual_cells[best_key], True

        print(
            f"COLUMN NOT FOUND: expected='{column}' "
            f"available={list(actual_cells.keys())}"
        )
        return None, False

    @classmethod
    def row_matches(
        cls,
        row,
        expected_values
    ):
        """
        Match a row against expected column/value pairs only.

        - Only columns present in expected_values are checked
        - Extra cells on the row are ignored
        - Cell values must match exactly (case/whitespace insensitive)
        """

        if not expected_values:
            return False

        actual_cells = row.get(
            "cells",
            {}
        )

        for column, expected_value in expected_values.items():

            actual_value, found = cls.find_cell_value(
                actual_cells,
                column
            )

            if not found:
                return False

            # Cell values must match exactly (not semantic)
            if not cls.values_exact_match(
                actual_value,
                expected_value
            ):
                return False

        return True

    @classmethod
    def find_matching_table(
        cls,
        tables,
        table_name
    ):
        best_table = None
        best_score = 0

        for table in tables:
            score = cls.table_name_score(
                table.get("name"),
                table_name
            )
            print(
                f"TABLE CANDIDATE: "
                f"name='{table.get('name')}' "
                f"expected='{table_name}' "
                f"score={score}"
            )
            if score > best_score:
                best_score = score
                best_table = table

        return best_table

    @classmethod
    def find_matching_row(
        cls,
        table,
        expected_values
    ):

        if not table:
            return None

        for row in table.get("rows", []):

            if cls.row_matches(
                row,
                expected_values
            ):
                return row

            pprint.pprint(row)

        return None

    @classmethod
    def find_matching_action(
        cls,
        row,
        action_name
    ):
        """
        Find an action within a matched table row.

        The row must already have been matched by the table and row
        matching logic. This method only searches the row's extracted
        action metadata.

        Action matching is case-insensitive and ignores surrounding
        whitespace. The returned value is the complete action metadata
        dictionary from the observer.
        """

        if not row:
            return None

        if not action_name:
            return None

        actions = row.get(
            "actions",
            []
        )

        expected_action = cls.normalize(
            action_name
        )

        if not expected_action:
            return None

        for action in actions:

            actual_action = cls.normalize(
                action.get("name")
            )

            if actual_action == expected_action:
                return action

        return None