ELEMENT_STATE_JS = r"""
        ({ target, context, elementType }) => {

            const normalize = value =>
                String(value || "")
                    .replace(/\\s+/g, " ")
                    .trim()
                    .toLowerCase();

            const expected = normalize(target);
            const expectedContext = normalize(context);

            if (!expected) {
                throw new Error("Element target cannot be empty");
            }

            function queryAllDeep(root, selector) {
                const results = new Set();
                function traverse(currentRoot) {
                    if (!currentRoot) {
                        return;
                    }
                    // Find matching elements in the current root.
                    currentRoot.querySelectorAll(selector)
                        .forEach(element => {
                            results.add(element);
                        });

                    // Find elements hosting open shadow roots.
                    const descendants =
                        currentRoot.querySelectorAll("*");

                    for (const element of descendants) {

                        if (element.shadowRoot) {

                            traverse(element.shadowRoot);
                        }
                    }
                }
                traverse(root);
                return Array.from(results);
            }

            function getComposedParent(element) {
                if (!element) {
                    return null;
                }

                // Handle elements assigned to a shadow DOM slot.
                if (element.assignedSlot) {
                    return element.assignedSlot;
                }

                // Normal DOM parent.
                if (element.parentElement) {
                    return element.parentElement;
                }

                // Cross the shadow root boundary.
                const root = element.getRootNode();

                if (root && root.host) {
                    return root.host;
                }

                return null;
            }

            function isInactive(element) {
                let current = element;
                while (current) {
                    if (
                        current.hasAttribute("inert") ||
                        current.inert === true
                    ) {
                        return true;
                    }

                    current = getComposedParent(current);
                }

                return false;
            }

            function closestComposed(element, selector) {
                let current = element;
                while (current) {
                    if (current.matches(selector)) {
                        return current;
                    }
                    current = getComposedParent(current);
                }
                return null;
            }

            function getReferencedElement(element, id) {
                if (!element || !id) {
                    return null;
                }
                const root = element.getRootNode();
                if (
                    root &&
                    typeof root.getElementById === "function"
                ) {

                    return root.getElementById(id);
                }
                return null;
            }

            const selectors = {

                field: [
                    "input:not([type='hidden'])",
                    "textarea",
                    "[role='textbox']",
                    "[contenteditable='true']"
                ],

                button: [
                    "button",
                    "input[type='button']",
                    "input[type='submit']",
                    "input[type='reset']",
                    "[role='button']"
                ],

                link: [
                    "a",
                    "[role='link']"
                ],

                dropdown: [
                    "select",
                    "[role='combobox']",
                    "[role='listbox']"
                ],

                checkbox: [
                    "input[type='checkbox']",
                    "[role='checkbox']"
                ],

                radio: [
                    "input[type='radio']",
                    "[role='radio']"
                ],

                section: [
                    "section",
                    "fieldset",
                    "[role='region']",
                    "[role='group']",
                    "[role='tabpanel']",
                    ".card",
                    ".collapse"
                ],

                text: [
                    "span",
                    "p",
                    "label",
                    "div",
                    "h1",
                    "h2",
                    "h3",
                    "h4",
                    "h5",
                    "h6"
                ],

                icon: [
                    "svg",
                    "i",
                    "img",
                    "[role='img']"
                ]
            };

            const allSelectors = Object.values(selectors).flat();

            const selector = elementType && selectors[elementType]
                ? selectors[elementType].join(",")
                : [...new Set(allSelectors)].join(",");

            const elements = queryAllDeep(
                document,
                selector
            );

            // -------------------------------------------------
            // Element names
            // -------------------------------------------------

            function getNames(element) {

                const names = new Set();

                function add(value) {

                    const name = normalize(value);

                    if (name) {
                        names.add(name);
                    }
                }

                add(element.getAttribute("aria-label"));
                add(element.getAttribute("placeholder"));
                add(element.getAttribute("title"));
                add(element.getAttribute("alt"));
                add(element.getAttribute("name"));
                add(element.getAttribute("id"));
                add(element.getAttribute("value"));

                if (element.labels) {
                    Array.from(element.labels).forEach(
                        label => add(label.textContent)
                    );
                }

                const labelledBy =
                    element.getAttribute("aria-labelledby");

                if (labelledBy) {
                    const labelText = labelledBy
                        .trim()
                        .split(/\\s+/)
                        .map(id => {

                            const label = getReferencedElement(
                                element,
                                id
                            );

                            return label
                                ? label.textContent
                                : "";

                        })
                        .filter(Boolean)
                        .join(" ");

                    add(labelText);
                }

                const parentLabel = closestComposed(
                    element,
                    "label"
                );

                if (parentLabel) {
                    add(parentLabel.textContent);
                }

                // Text-based elements
                const tag = element.tagName.toLowerCase();

                if (
                    [
                        "button", "a", "span", "p", "label",
                        "h1", "h2", "h3", "h4", "h5", "h6"
                    ].includes(tag)
                ) {
                    add(element.textContent);
                }

                // Custom buttons
                if (
                    element.getAttribute("role") === "button"
                ) {
                    add(element.textContent);
                }

                // Section headings
                if (elementType === "section") {

                    const headings = element.querySelectorAll(
                        "h1,h2,h3,h4,h5,h6,legend,.collapse-title"
                    );

                    headings.forEach(heading => {
                        add(heading.textContent);
                    });
                }

                // Common field wrappers
                if (
                    ["field", "dropdown", "checkbox", "radio"]
                        .includes(elementType)
                ) {

                    const wrapper = closestComposed(
                        element,
                        ".form-control,.form-group,.field,.input-group"
                    );

                    if (wrapper) {

                        queryAllDeep(wrapper, "label").forEach(
                            label => add(label.textContent)
                        );
                    }
                }

                return Array.from(names);
            }

            const CONTEXT_CONTAINER_SELECTOR = [
                ".card",
                ".collapse",
                ".panel",
                ".accordion-item",
                ".modal",
                "section",
                "article",
                "fieldset",
                "dialog",
                "form",
                "[role='region']",
                "[role='group']",
                "[role='dialog']",
                "[role='tabpanel']"
            ].join(",");

            const CONTEXT_HEADING_SELECTOR = [
                "h1",
                "h2",
                "h3",
                "h4",
                "h5",
                "h6",
                "legend",
                "[role='heading']",
                ".card-title",
                ".collapse-title",
                ".panel-title",
                ".modal-title",
                ".dialog-title",
                ".accordion-title",
                ".section-title"
            ].join(",");

            // -------------------------------------------------
            // Context names
            // -------------------------------------------------

            function getContextNames(container) {
                const names = new Set();
                function add(value) {
                    const name = normalize(value);

                    if (name) {
                        names.add(name);
                    }
                }

                // ------------------------------------------
                // Container attributes
                // ------------------------------------------
                add(container.getAttribute("aria-label"));
                add(container.getAttribute("title"));

                // ------------------------------------------
                // aria-labelledby
                // ------------------------------------------
                const labelledBy =
                    container.getAttribute("aria-labelledby");

                if (labelledBy) {

                    const labelText = labelledBy
                        .trim()
                        .split(/\\s+/)
                        .map(id => {
                            const label = getReferencedElement(container,id);
                            return label
                                ? label.textContent
                                : "";

                        })
                        .filter(Boolean)
                        .join(" ");

                    add(labelText);
                }

                // ------------------------------------------
                // Container headings
                // ------------------------------------------
                const headings = queryAllDeep(
                    container,
                    CONTEXT_HEADING_SELECTOR
                );

                for (const heading of headings) {

                    // Find the container that actually
                    // owns this heading.

                    const headingOwner = closestComposed(
                        heading,
                        CONTEXT_CONTAINER_SELECTOR
                    );

                    // Ignore headings belonging to
                    // nested or unrelated containers.

                    if (headingOwner !== container) {
                        continue;
                    }

                    add(heading.textContent);
                }

                return Array.from(names);
            }


            function getElementContexts(element) {
                const contexts = new Set();
                let current = getComposedParent(element);
                while (current) {
                    if (
                        current === document.body ||
                        current === document.documentElement
                    ) {
                        break;
                    }

                    if (
                        current.matches(
                            CONTEXT_CONTAINER_SELECTOR
                        )
                    ) {
                        const names = getContextNames(current);
                        names.forEach(name => {
                            contexts.add(name);
                        });
                    }
                    current = getComposedParent(current);
                }
                return Array.from(contexts);
            }

            function contextExists() {
                if (!expectedContext) {
                    return true;
                }

                const containers = queryAllDeep(
                    document,
                    CONTEXT_CONTAINER_SELECTOR
                );

                for (const container of containers) {

                    const names =
                        getContextNames(container);

                    if (names.includes(expectedContext)) {
                        return true;
                    }
                }

                return false;
            }

            // -------------------------------------------------
            // Context matching
            // -------------------------------------------------

            function matchesContext(element) {

                if (!expectedContext) {
                    return true;
                }

                return getElementContexts(element).includes(
                    expectedContext
                );
            }

            // -------------------------------------------------
            // Visibility
            // -------------------------------------------------

            function isDisplayed(element) {
                let current = element;
                while (current) {
                    const style =
                        window.getComputedStyle(current);
                    if (
                        style.display === "none" ||
                        (
                            current !== element &&
                            style.contentVisibility === "hidden"
                        )
                    ) {
                        return false;
                    }
                    current = getComposedParent(current);
                }

                const style =
                    window.getComputedStyle(element);
                if (
                    style.visibility === "hidden" ||
                    style.visibility === "collapse"
                ) {
                    return false;
                }

                const rect =
                    element.getBoundingClientRect();

                return (
                    rect.width > 0 &&
                    rect.height > 0 &&
                    element.getClientRects().length > 0
                );
            }

            // -------------------------------------------------
            // Disabled state
            // -------------------------------------------------

            function isDisabled(element) {
                // Native disabled state.
                if (element.matches(":disabled")) {
                    return true;
                }

                // Declared ARIA disabled state.
                let current = element;

                while (current) {

                    const ariaDisabled =
                        current.getAttribute("aria-disabled");

                    if (ariaDisabled === "true") {
                        return true;
                    }

                    if (ariaDisabled === "false") {
                        return false;
                    }

                    current = getComposedParent(current);
                }

                return false;
            }

            // -------------------------------------------------
            // Readonly state
            // -------------------------------------------------

            function getReadonlyState(element) {

                const tag = element.tagName.toLowerCase();

                const readonlyInputTypes = new Set([
                    "text",
                    "search",
                    "url",
                    "tel",
                    "email",
                    "password",
                    "date",
                    "month",
                    "week",
                    "time",
                    "datetime-local",
                    "number"
                ]);

                const supportsNativeReadonly =
                    tag === "textarea" ||
                    (
                        tag === "input" &&
                        readonlyInputTypes.has(element.type)
                    );

                const nativeReadonly =
                    supportsNativeReadonly &&
                    element.readOnly === true;

                const ariaReadonly =
                    element.getAttribute("aria-readonly") === "true";

                const contentEditable =
                    element.isContentEditable;

                const disabled =
                    isDisabled(element);

                return {
                    nativeReadonly,
                    ariaReadonly,
                    contentEditable,
                    disabled,
                    readonly:
                        !disabled &&
                        (
                            nativeReadonly ||
                            (
                                tag !== "input" &&
                                tag !== "textarea" &&
                                element.getAttribute("role") === "textbox" &&
                                ariaReadonly &&
                                !contentEditable
                            )
                        )
                };
            }

            // -------------------------------------------------
            // Find matching elements
            // -------------------------------------------------
            if (!contextExists()) {

                return {
                    status: "CONTEXT_NOT_FOUND",
                    count: 0,
                    visible_count: 0,
                    matches: [],
                    context: expectedContext
                };
            }

            const matches = [];
            for (const element of elements) {
                const names = getNames(element);
                if (!names.includes(expected)) {
                    continue;
                }
                if (!matchesContext(element)) {
                    continue;
                }
                const readonlyState = getReadonlyState(element);

                matches.push({
                    tag: element.tagName.toLowerCase(),
                    id: element.id || "",
                    name: element.getAttribute("name") || "",
                    testId: element.getAttribute("data-testid") || "",
                    labels: names,
                    contexts: getElementContexts(element),
                    visible: isDisplayed(element),
                    inactive: isInactive(element),
                    disabled: readonlyState.disabled,
                    readonly: readonlyState.readonly,
                    nativeReadonly: readonlyState.nativeReadonly,
                    ariaReadonly: readonlyState.ariaReadonly,
                    contentEditable: readonlyState.contentEditable
                });
            }

            return {
                status: matches.length ? "FOUND" : "NOT_FOUND",
                count: matches.length,
                visible_count: matches.filter(
                    match => match.visible
                ).length,
                matches
            };
        }
        """

ELEMENT_PROPERTIES_JS = r"""
element => {

    function getComposedParent(element) {

        if (!element) {
            return null;
        }

        if (element.assignedSlot) {
            return element.assignedSlot;
        }

        if (element.parentElement) {
            return element.parentElement;
        }

        const root = element.getRootNode();

        return root && root.host
            ? root.host
            : null;
    }

    function isInactive(element) {

        let current = element;

        while (current) {

            if (
                current.hasAttribute("inert") ||
                current.inert === true
            ) {
                return true;
            }

            current = getComposedParent(current);
        }

        return false;
    }

    function isDisabled(element) {

        if (element.matches(":disabled")) {
            return true;
        }

        let current = element;

        while (current) {

            const value =
                current.getAttribute("aria-disabled");

            if (value === "true") {
                return true;
            }

            if (value === "false") {
                return false;
            }

            current = getComposedParent(current);
        }

        return false;
    }

    const tag = element.tagName.toLowerCase();

    const readonlyInputTypes = new Set([
        "text",
        "search",
        "url",
        "tel",
        "email",
        "password",
        "date",
        "month",
        "week",
        "time",
        "datetime-local",
        "number"
    ]);

    const supportsNativeReadonly =
        tag === "textarea" ||
        (
            tag === "input" &&
            readonlyInputTypes.has(element.type)
        );

    const nativeReadonly =
        supportsNativeReadonly &&
        element.readOnly === true;

    const ariaReadonly =
        element.getAttribute("aria-readonly") === "true";

    const contentEditable =
        element.isContentEditable;

    const disabled = isDisabled(element);

    return {
        tag,
        id: element.id || "",
        disabled,
        nativeReadonly,
        ariaReadonly,
        contentEditable,
        testId: element.getAttribute("data-testid") || "",
        inactive: isInactive(element),
        readonly:
            !disabled &&
            (
                nativeReadonly ||
                (
                    tag !== "input" &&
                    tag !== "textarea" &&
                    element.getAttribute("role") === "textbox" &&
                    ariaReadonly &&
                    !contentEditable
                )
            )
    };
}
"""