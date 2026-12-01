from __future__ import annotations


class UISelectors:
    """
    Common UI selectors used throughout the framework.

    These selectors are intentionally generic so they work
    across most web applications and UI frameworks.

    Individual projects can extend or override these lists
    if required.
    """

    # ==========================================================
    # SPINNERS / LOADERS
    # ==========================================================

    SPINNERS = [

        # Generic
        ".spinner",
        ".loading",
        ".loader",
        ".busy",

        # Bootstrap
        ".spinner-border",
        ".spinner-grow",

        # Material UI
        ".MuiCircularProgress-root",
        ".MuiLinearProgress-root",

        # Ant Design
        ".ant-spin",

        # PrimeNG
        ".p-progress-spinner",

        # Common attributes
        "[role='progressbar']",
        "[aria-busy='true']",

    ]

    # ==========================================================
    # MODALS / DIALOGS
    # ==========================================================

    MODALS = [

        # HTML Dialog
        "dialog[open]",

        # Bootstrap
        ".modal.show",

        # Material UI
        ".MuiDialog-root",

        # Ant Design
        ".ant-modal-wrap",

        # PrimeNG
        ".p-dialog",

        # Generic
        "[role='dialog']",
        "[aria-modal='true']",
        ".modal",
        ".modal-dialog",
        ".popup",
        ".dialog",
        ".ReactModal__Content",
        ".ant-modal",
        ".cdk-overlay-pane"
    ]

    # ==========================================================
    # TOASTS / NOTIFICATIONS
    # ==========================================================

    TOASTS = [

        # Generic
        "[role='alert']",

        # Bootstrap
        ".toast",

        # Material UI
        ".MuiSnackbar-root",
        ".MuiAlert-root",

        # Ant Design
        ".ant-notification-notice",
        ".ant-message-notice",

        # PrimeNG
        ".p-toast-message",

        # Toastify
        ".Toastify__toast",
        "[class*='Toastify__toast']",

    ]

    # ==========================================================
    # VALIDATION
    # ==========================================================

    VALIDATION_MESSAGES = [

        # Generic
        ".error",
        ".errors",
        ".error-message",
        ".validation-error",

        # Bootstrap
        ".invalid-feedback",

        # Material UI
        ".Mui-error",
        ".MuiFormHelperText-root",

        # Angular Material
        "mat-error",

        # Ant Design
        ".ant-form-item-explain-error",

        # PrimeNG
        ".p-error",

        # Generic accessibility
        "[aria-invalid='true']",
        "[role='alert']",

    ]

    INVALID_FIELDS = [

        "[aria-invalid='true']",
        ".is-invalid",
        ".ng-invalid",
        ".Mui-error input",
        ".p-invalid",

    ]