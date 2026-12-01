from __future__ import annotations

import threading
from typing import Any, Dict, List


class TransientUIObserver:
    """
    Continuously observes the browser DOM for transient UI elements.

    Examples:

        - Toasts
        - Snackbars
        - Temporary notifications
        - Temporary alert messages

    The observer runs continuously for the lifetime of the test.

    Each action can create an observation boundary using mark().
    Events captured after that boundary can then be retrieved using
    get_since().
    """

    def __init__(self, page):

        self.page = page

        self._events: List[Dict[str, Any]] = []

        self._lock = threading.Lock()

        self._started = False

    # ==========================================================
    # START
    # ==========================================================

    def start(self):
        """
        Start continuous transient UI observation.

        The observer is installed in:

        1. The current page immediately.
        2. Every future document created by navigation.

        Calling start() multiple times is safe.
        """

        if self._started:
            return

        #
        # Expose Python callback to browser JavaScript
        #
        self.page.expose_function(
            "__ai_test_agent_capture_transient_ui",
            self._capture_event
        )

        #
        # Install the observer script for all future documents
        #
        self.page.add_init_script(
            self._get_observer_script()
        )

        #
        # Install the observer script in the current document
        #
        self.page.evaluate(
            self._get_observer_script()
        )

        #
        # Start the observer in the current document
        #
        self.page.evaluate(
            self._get_start_script()
        )

        self._started = True

    # ==========================================================
    # EVENT CAPTURE
    # ==========================================================

    def _capture_event(
        self,
        event: Dict[str, Any]
    ):

        if not event:

            return

        with self._lock:

            self._events.append(event)

    # ==========================================================
    # MARK
    # ==========================================================

    def mark(self) -> int:
        """
        Return the current event position.

        This creates an observation boundary.

        Example:

            boundary = observer.mark()

            execute action

            events = observer.get_since(boundary)
        """

        with self._lock:

            return len(self._events)

    # ==========================================================
    # GET EVENTS
    # ==========================================================

    def get_since(
        self,
        boundary: int
    ) -> List[Dict[str, Any]]:
        """
        Return events captured after the supplied boundary.
        """

        with self._lock:

            return list(
                self._events[boundary:]
            )

    # ==========================================================
    # CLEAR
    # ==========================================================

    def clear(self):

        with self._lock:

            self._events.clear()

    # ==========================================================
    # STOP
    # ==========================================================

    def stop(self):
        """
        Stop the browser-side MutationObserver.
        """

        if not self._started:

            return

        try:

            self.page.evaluate(
                """
                () => {

                    if (
                        window
                            .__ai_test_agent_transient_ui_observer
                    ) {

                        window
                            .__ai_test_agent_transient_ui_observer
                            .disconnect();

                        window
                            .__ai_test_agent_transient_ui_observer
                            = null;
                    }
                }
                """
            )

        except Exception:

            pass

        self._started = False

    # ==========================================================
    # OBSERVER SCRIPT
    # ==========================================================

    @staticmethod
    def _get_observer_script():

        return """

        (() => {

            //
            // Prevent duplicate installation
            //
            if (
                window
                    .__ai_test_agent_transient_ui_installed
            ) {

                return;
            }

            //
            // Extract transient UI information
            //
            window
                .__ai_test_agent_extract_transient_ui
                = function(element) {

                    if (!element) {

                        return null;
                    }

                    //
                    // Ignore elements that are not visible
                    //
                    const style =
                        window.getComputedStyle(
                            element
                        );

                    const rect =
                        element.getBoundingClientRect();

                    if (

                        style.display === 'none'

                        ||

                        style.visibility === 'hidden'

                        ||

                        parseFloat(
                            style.opacity || '1'
                        ) === 0

                        ||

                        rect.width === 0

                        ||

                        rect.height === 0

                    ) {

                        return null;
                    }

                    const className =
                        element.className || '';

                    const role =
                        element.getAttribute(
                            'role'
                        ) || '';

                    const text =
                        (
                            element.innerText
                            || element.textContent
                            || ''
                        ).trim();

                    if (!text) {

                        return null;
                    }

                    //
                    // Toastify
                    //
                    if (

                        element.matches(
                            '.Toastify__toast'
                        )

                        ||

                        className
                            .toString()
                            .includes(
                                'Toastify__toast'
                            )

                    ) {

                        return {

                            type: 'toast',

                            framework: 'toastify',

                            text: text,

                            class_name:
                                className
                                    .toString(),

                            role: role,

                            selector:
                                '.Toastify__toast',

                            timestamp:
                                Date.now()
                        };
                    }

                    //
                    // Generic alert
                    //
                    if (

                        role === 'alert'

                    ) {

                        return {

                            type: 'toast',

                            framework: 'generic',

                            text: text,

                            class_name:
                                className
                                    .toString(),

                            role: role,

                            selector:
                                '[role="alert"]',

                            timestamp:
                                Date.now()
                        };
                    }

                    //
                    // Bootstrap toast
                    //
                    if (

                        element.matches(
                            '.toast'
                        )

                    ) {

                        return {

                            type: 'toast',

                            framework: 'bootstrap',

                            text: text,

                            class_name:
                                className
                                    .toString(),

                            role: role,

                            selector:
                                '.toast',

                            timestamp:
                                Date.now()
                        };
                    }

                    //
                    // Material UI Snackbar
                    //
                    if (

                        element.matches(
                            '.MuiSnackbar-root'
                        )

                        ||

                        element.matches(
                            '.MuiAlert-root'
                        )

                    ) {

                        return {

                            type: 'toast',

                            framework: 'material-ui',

                            text: text,

                            class_name:
                                className
                                    .toString(),

                            role: role,

                            selector:
                                '.MuiSnackbar-root',

                            timestamp:
                                Date.now()
                        };
                    }

                    //
                    // Ant Design
                    //
                    if (

                        element.matches(
                            '.ant-notification-notice'
                        )

                        ||

                        element.matches(
                            '.ant-message-notice'
                        )

                    ) {

                        return {

                            type: 'toast',

                            framework: 'ant-design',

                            text: text,

                            class_name:
                                className
                                    .toString(),

                            role: role,

                            selector:
                                '.ant-notification-notice',

                            timestamp:
                                Date.now()
                        };
                    }

                    //
                    // PrimeNG
                    //
                    if (

                        element.matches(
                            '.p-toast-message'
                        )

                    ) {

                        return {

                            type: 'toast',

                            framework: 'primeng',

                            text: text,

                            class_name:
                                className
                                    .toString(),

                            role: role,

                            selector:
                                '.p-toast-message',

                            timestamp:
                                Date.now()
                        };
                    }

                    return null;
                };

            //
            // Process a node and its descendants
            //
            window
                .__ai_test_agent_process_transient_node
                = function(node) {

                    if (

                        !node

                        ||

                        node.nodeType
                        !== Node.ELEMENT_NODE

                    ) {

                        return;
                    }

                    const elements = [

                        node,

                        ...node.querySelectorAll(
                            '*'
                        )

                    ];

                    for (

                        const element
                        of elements

                    ) {

                        const event =
                            window
                                .__ai_test_agent_extract_transient_ui(
                                    element
                                );

                        if (

                            event

                        ) {

                            window
                                .__ai_test_agent_capture_transient_ui(
                                    event
                                );
                        }
                    }
                };

            //
            // Create MutationObserver
            //
            const observer =
                new MutationObserver(
                    mutations => {

                        for (
                            const mutation
                            of mutations
                        ) {

                            //
                            // New DOM nodes
                            //
                            if (
                                mutation.type === 'childList'
                            ) {

                                for (
                                    const node
                                    of mutation.addedNodes
                                ) {

                                    window
                                        .__ai_test_agent_process_transient_node(
                                            node
                                        );
                                }
                            }

                            //
                            // Existing element changed
                            //
                            if (
                                mutation.type === 'attributes'
                            ) {

                                window
                                    .__ai_test_agent_process_transient_node(
                                        mutation.target
                                    );
                            }

                            //
                            // Text changed
                            //
                            if (
                                mutation.type === 'characterData'
                            ) {

                                const parent =
                                    mutation.target.parentElement;

                                if (
                                    parent
                                ) {

                                    window
                                        .__ai_test_agent_process_transient_node(
                                            parent
                                        );
                                }
                            }
                        }
                    }
                );

            //
            // Start observing
            //
            const startObserver =
                function() {

                    if (

                        !document.body

                    ) {

                        return;
                    }

                    observer.observe(
                        document.body,
                        {
                            childList: true,
                            subtree: true,
                            attributes: true,
                            characterData: true
                        }
                    );

                    window
                        .__ai_test_agent_transient_ui_observer
                        = observer;
                };

            //
            // Expose start function
            //
            window
                .__ai_test_agent_install_transient_ui_observer
                = startObserver;

            window
                .__ai_test_agent_transient_ui_installed
                = true;

            //
            // Automatically start the observer in this document
            //
            if (
                document.body
            ) {

                startObserver();

            } else {

                document.addEventListener(
                    'DOMContentLoaded',
                    startObserver,
                    {
                        once: true
                    }
                );
            }

        })();

        """

    # ==========================================================
    # START SCRIPT
    # ==========================================================

    @staticmethod
    def _get_start_script():

        return """

        () => {

            if (

                window
                    .__ai_test_agent_install_transient_ui_observer

            ) {

                window
                    .__ai_test_agent_install_transient_ui_observer();

            }

        }

        """
    
    def get_recent_events(

        self,

        limit: int = 10

    ) -> List[Dict[str, Any]]:

        """
        Return the most recent transient UI events.
        """

        with self._lock:

            return self._events[-limit:]