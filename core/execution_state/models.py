from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional


# ==========================================================
# ENUMS
# ==========================================================

class VisibilityState(str, Enum):
    """Represents the visibility state of a UI element."""

    VISIBLE = "visible"
    HIDDEN = "hidden"
    UNKNOWN = "unknown"


class Severity(str, Enum):
    """Severity level for messages."""

    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class NavigationType(str, Enum):
    """Type of navigation detected."""

    NONE = "none"
    PAGE_LOAD = "page_load"
    URL_CHANGE = "url_change"
    HASH_CHANGE = "hash_change"
    RELOAD = "reload"
    NEW_TAB = "new_tab"


# ==========================================================
# SNAPSHOT
# ==========================================================

@dataclass
class Snapshot:
    """Represents the page before/after an action."""

    url: str = ""
    title: str = ""
    dom_hash: str = ""
    visible_text: str = ""
    element_count: int = 0
    text_lines: List[str] = field(default_factory=list)
    elements: List[DOMElementSnapshot] = field(default_factory=list)
    key_values: List[KeyValueSnapshot] = field(default_factory=list)
    table_rows: List[TableRowSnapshot] = field(default_factory=list)

@dataclass
class DOMElementSnapshot:
    """
    Represents a visible DOM element captured during a page snapshot.
    """
    tag: str = ""
    text: str = ""
    role: str = ""
    aria_label: str = ""
    name: str = ""
    id: str = ""
    value: str = ""
    placeholder: str = ""
    test_id: str = ""
    selector_hint: str = ""

@dataclass
class KeyValueSnapshot:
    """
    Represents a semantic key/value relationship discovered
    in the DOM.
    """
    label: str = ""
    value: str = ""
    source: str = ""

@dataclass
class TableRowSnapshot:
    """
    Represents a table row captured from the DOM.
    """
    table_index: int = 0
    headers: List[str] = field(default_factory=list)
    values: List[str] = field(default_factory=list)

# ==========================================================
# PAGE DIFFERENCE
# ==========================================================

@dataclass
class PageDiff:
    """
    Represents the differences between two page snapshots.
    """

    url_changed: bool = False
    title_changed: bool = False
    dom_changed: bool = False
    text_changed: bool = False
    element_count_changed: bool = False
    previous_url: str = ""
    current_url: str = ""
    previous_title: str = ""
    current_title: str = ""
    element_count_difference: int = 0

    @property

    def has_changes(self) -> bool:
        return any([
            self.url_changed,
            self.title_changed,
            self.dom_changed,
            self.text_changed,
            self.element_count_changed
        ])

# ==========================================================
# INDIVIDUAL STATES
# ==========================================================

@dataclass
class SpinnerState:
    state: VisibilityState = VisibilityState.UNKNOWN
    selector: str = ""
    text: str = ""


@dataclass
class ModalState:
    state: VisibilityState = VisibilityState.HIDDEN
    selector: str = ""
    title: str = ""
    message: str = ""
    buttons: List[str] = field(default_factory=list)
    primary_button: str = ""


@dataclass
class ToastState:
    state: VisibilityState = VisibilityState.HIDDEN
    selector: str = ""
    message: str = ""
    title: str = ""
    severity: Severity = Severity.INFO


@dataclass
class ValidationState:
    has_errors: bool = False
    messages: List[str] = field(default_factory=list)
    invalid_fields: List[str] = field(default_factory=list)


@dataclass
class NavigationState:
    """
    Represents navigation-related observations.
    """

    url_changed: bool = False
    hash_changed: bool = False
    previous_url: str = ""
    current_url: str = ""

@dataclass
class PopupState:
    opened: bool = False
    title: str = ""

@dataclass
class TableState:
    changed: bool = False
    row_count: int = 0
    column_count: int = 0
    selected_rows: int = 0
    edited_cells: list = field(default_factory=list)
    sorted_column: str = ""
    filter_applied: bool = False
    current_page: int = 1
    total_pages: int = 1

@dataclass
class DownloadState:
    started: bool = False
    filename: str = ""

# ==========================================================
# GENERATED DATA
# ==========================================================
@dataclass
class GeneratedData:
    """
    Represents a value generated or exposed by the application
    as a result of an action.
    """

    value: str = ""
    data_type: str = ""
    source: str = ""
    label: str = ""
    confidence: float = 0.0


@dataclass
class GeneratedDataState:
    """
    Represents values that appear to have been generated or
    exposed as a result of the executed action.
    """

    found: bool = False
    items: List[GeneratedData] = field(default_factory=list)

# ==========================================================
# EXECUTION STATE
# ==========================================================

@dataclass
class ExecutionState:
    """
    Represents the complete UI state immediately after
    executing a test step.
    """

    spinner: SpinnerState = field(default_factory=SpinnerState)
    modal: ModalState = field(default_factory=ModalState)
    toast: ToastState = field(default_factory=ToastState)
    validation: ValidationState = field(default_factory=ValidationState)
    navigation: NavigationState = field(default_factory=NavigationState)
    table: TableState = field(default_factory=TableState)
    popup: PopupState = field(default_factory=PopupState)
    download: DownloadState = field(default_factory=DownloadState)
    generated_data: GeneratedDataState = field(default_factory=GeneratedDataState)
    page_diff: Optional[PageDiff] = None
    screenshot_path: str = ""


    def to_dict(self):
        return asdict(self)

@dataclass
class PageContext:
    page: any
    before: Snapshot
    after: Snapshot
    diff: PageDiff | None = None

