MODAL_SELECTORS = [
    "[role='dialog']",
    ".modal",
    ".modal-dialog",
    ".popup",
    ".dialog",
    ".MuiDialog-root",
    ".ReactModal__Content",
    ".ant-modal",
    ".p-dialog",
    ".cdk-overlay-pane"
]

"""
Common selectors used by execution state detectors.
"""

SPINNER_SELECTORS = [
    ".spinner",
    ".loading",
    ".loader",
    ".busy",
    ".progress",
    "[role='progressbar']",
    "[aria-busy='true']",
    ".MuiCircularProgress-root",
    ".ant-spin",
    ".ngx-spinner"
]

TOAST_SELECTORS = [
    ".toast",
    ".toast-message",
    ".notification",
    ".snackbar",
    ".alert",
    ".alert-success",
    ".alert-danger",
    ".alert-warning",
    ".MuiAlert-root",
    ".MuiSnackbar-root",
    ".ant-message",
    ".ant-notification",
    ".p-toast",
    "[role='alert']",
    "[role='status']"
]

SUCCESS_KEYWORDS = [
    "saved",
    "created",
    "updated",
    "completed",
    "success"
]

ERROR_KEYWORDS = [
    "failed",
    "error",
    "unable",
    "invalid"
]

WARNING_KEYWORDS = [
    "warning",
    "expired",
    "duplicate"
]

VALIDATION_SELECTORS = [
    ".error",
    ".field-error",
    ".validation",
    ".validation-error",
    ".invalid-feedback",
    ".text-danger",
    ".Mui-error",
    ".ant-form-item-explain-error",
    ".p-error",
    "[role='alert']"
]