from core.dom_utils import SCROLL_UTILS_JS

class UIObserver:

    def __init__(self, page):
        self.page = page

    def get_scroll_info(self, locator):
        return locator.evaluate(
            f"""
            element => {{
                {SCROLL_UTILS_JS}
                return getScrollInfo(element);
            }}
            """
        )

    def get_interactive_elements(self):
        elements = []
        locators = self.page.locator("input, button, textarea, select, a")
        count = locators.count()
        for i in range(count):
            el = locators.nth(i)
            elements.append({
                "tag": el.evaluate("e => e.tagName"),
                "text": el.inner_text().strip() if el.inner_text() else "",
                "placeholder": el.get_attribute("placeholder"),
                "type": el.get_attribute("type"),
                "ariaLabel": el.get_attribute("aria-label"),
                "id": el.get_attribute("id")
            })
        return elements

    # Clickable elements
    def get_clickable_button_elements(self):
        selector = """
        button,
        input[type='button'],
        input[type='submit'],
        [role='button']
        """

        return self.page.locator(selector).evaluate_all("""
            elements => {
                return elements
                    .filter(el => {
                        const style = window.getComputedStyle(el)
                        const visible =
                            style.display !== 'none' &&
                            style.visibility !== 'hidden' &&
                            el.offsetWidth > 0 &&
                            el.offsetHeight > 0
                        return visible && !el.disabled
                    })
                    .map(el => {
                        const rect = el.getBoundingClientRect()
                        const centerX = rect.left + rect.width / 2
                        const centerY = rect.top + rect.height / 2
                        const topElement =
                            document.elementFromPoint(centerX, centerY)
                        const isTopMost =
                            topElement === el ||
                            el.contains(topElement)
                        let modalDepth = 0
                        let parent = el.parentElement
                        while (parent) {
                            const cls =
                                (parent.className || '').toString().toLowerCase()
                            const role =
                                (parent.getAttribute('role') || '').toLowerCase()
                            if (
                                cls.includes('modal') ||
                                cls.includes('dialog') ||
                                role === 'dialog'
                            ) {
                                modalDepth++
                            }
                            parent = parent.parentElement
                        }

                        // ========================================
                        // CARD / CONTAINER CONTEXT EXTRACTION
                        // Prefer nearest section label over panel header.
                        // Footer actions use the panel header instead.
                        // ========================================
                        let cardTitle = ""
                        let cardText = ""
                        let containerId = ""

                        const HEADER_SELECTOR =
                            'h1,h2,h3,h4,h5,h6,[role="heading"],header,[class*="semibold"][class*="uppercase"]'

                        const isSectionHeader = (node) => {
                            if (!node || node.nodeType !== 1) return false
                            const tag = node.tagName.toLowerCase()
                            if (
                                ['h1','h2','h3','h4','h5','h6','header']
                                    .includes(tag)
                            ) {
                                return true
                            }
                            if (
                                (node.getAttribute('role') || '')
                                    .toLowerCase() === 'heading'
                            ) {
                                return true
                            }
                            const cls =
                                (node.className || '').toString()
                            return (
                                cls.includes('semibold') ||
                                cls.includes('uppercase')
                            )
                        }

                        const titleFrom = (node) => {
                            const t = (
                                node.innerText ||
                                node.textContent ||
                                ''
                            ).trim()
                            if (!t || t.length > 120) return ""
                            return t.split('\\n')[0].trim()
                        }

                        const findPanelHeader = (node) => {
                            const panel =
                                node.closest(
                                    '[role="dialog"], aside, [class*="drawer"], [class*="modal"], [class*="fixed"]'
                                ) ||
                                node.closest('form')?.parentElement
                            if (!panel) return ""
                            const header = panel.querySelector(
                                ':scope > header, header, h1, h2'
                            )
                            return header ? titleFrom(header) : ""
                        }

                        const findNearestCardTitle = (node) => {
                            // Footer / dialog chrome → panel title
                            if (node.closest('footer')) {
                                return findPanelHeader(node)
                            }

                            let current = node
                            while (
                                current &&
                                current !== document.body
                            ) {
                                let sibling =
                                    current.previousElementSibling
                                while (sibling) {
                                    if (isSectionHeader(sibling)) {
                                        const t = titleFrom(sibling)
                                        if (t) return t
                                    }
                                    const headers =
                                        sibling.querySelectorAll(
                                            HEADER_SELECTOR
                                        )
                                    for (
                                        let i = headers.length - 1;
                                        i >= 0;
                                        i--
                                    ) {
                                        const t = titleFrom(
                                            headers[i]
                                        )
                                        if (t) return t
                                    }
                                    sibling =
                                        sibling.previousElementSibling
                                }
                                current = current.parentElement
                            }

                            return findPanelHeader(node)
                        }

                        cardTitle = findNearestCardTitle(el)

                        // Find nearest meaningful container
                        let container =
                            el.closest(
                                '[class*="Card"], [class*="card"], article, section, [role="group"], [class*="semibold"][class*="uppercase"]'
                            )

                        // Fallback: walk up until we find a reasonably sized container
                        if (!container) {
                            let current = el.parentElement
                            while (current) {
                                const textLength =
                                    (current.innerText || "").trim().length
                                if (
                                    textLength > 5 &&
                                    textLength < 2000
                                ) {
                                    container = current
                                    break
                                }
                                current = current.parentElement
                            }
                        }

                        if (container) {
                            containerId =
                                container.id || ""

                            // ------------------------------------
                            // Entire container text
                            // ------------------------------------

                            cardText =
                                container.innerText?.trim() || ""
                            // Prevent huge payloads
                            if (cardText.length > 1000) {
                                cardText =
                                    cardText.substring(0, 1000)
                            }
                        }

                        return {
                            tag: el.tagName.toLowerCase(),
                            text:
                                (
                                    el.tagName.toLowerCase() === 'button'
                                        ? el.textContent?.trim()
                                        : el.innerText?.trim()
                                ) ||
                                el.getAttribute('aria-label') ||
                                (
                                    el.getAttribute('aria-labelledby')
                                        ? document.getElementById(
                                            el.getAttribute('aria-labelledby')
                                        )?.innerText?.trim()
                                        : ''
                                ) ||
                                el.getAttribute('alt') ||
                                el.getAttribute('placeholder') ||
                                el.getAttribute('value') ||
                                el.getAttribute('title') ||
                                '',
                            directText:
                                Array.from(el.childNodes)
                                    .filter(
                                        n => n.nodeType === Node.TEXT_NODE
                                    )
                                    .map(n => (n.textContent || '').trim())
                                    .filter(Boolean)
                                    .join(' ')
                                    .trim(),

                            // NEW CONTEXT FIELDS
                            cardTitle: cardTitle,
                            cardText: cardText,
                            containerId: containerId,

                            id: el.id || '',
                            class: (el.className || '').toString(),
                            type: el.tagName.toLowerCase() === 'button'
                                    ? (el.getAttribute('type') || '')
                                    : (el.type || ''),
                            alt: el.getAttribute('alt') || '',
                            ariaLabel: el.getAttribute('aria-label') || '',
                            ariaLabelledBy:
                                el.getAttribute('aria-labelledby') || '',
                            placeholder:
                                el.getAttribute('placeholder') || '',
                            name: el.getAttribute('name') || '',
                            role: el.getAttribute('role') || '',
                            forAttr:
                                el.getAttribute('for') || '',
                            value: el.value || '',
                            title:
                                el.getAttribute('title') || '',
                            onclick:
                                el.getAttribute('onclick') || '',
                            top: rect.top,
                            left: rect.left,
                            width: rect.width,
                            height: rect.height,
                            zIndex:
                                parseInt(
                                    window.getComputedStyle(el).zIndex
                                ) || 0,
                            isTopMost,
                            modalDepth
                        }
                    })
                    .filter(el =>
                        el.text ||
                        el.tag === 'button' ||
                        el.tag === 'img' ||
                        (
                            el.tag === 'input' &&
                            ['submit', 'button', 'radio', 'checkbox']
                                .includes(el.type)
                        ) ||
                        el.role === 'button' ||
                        el.onclick
                    )
                
            }
        """)

    def get_clickable_elements(self, includeOffScreen = True):
        selector = """
        p,
        div,
        label,
        span,
        img,
        button,
        a,
        input[type='button'],
        input[type='submit'],
        input[type='checkbox'],
        input[type='radio'],
        [role='button']
        """

        javascript = """
            (elements, includeOffScreen) => {
                {SCROLL_UTILS_JS}
                function getElementHierarchy(el, maxParents = 3) {
                    const hierarchy = [];
                    let current = el.parentElement;
                    for (let level = 1; level <= maxParents && current; level++) {
                        const rect = current.getBoundingClientRect();
                        const style = window.getComputedStyle(current);
                        hierarchy.push({
                            level,
                            tag: current.tagName.toLowerCase(),
                            id: current.id || '',
                            className:
                                typeof current.className === 'string'
                                    ? current.className
                                    : '',
                            role: current.getAttribute('role') || '',
                            ariaLabel: current.getAttribute('aria-label') || '',
                            name: current.getAttribute('name') || '',
                            dataTestId: current.getAttribute('data-testid') || '',
                            dataCy: current.getAttribute('data-cy') || '',
                            text: (current.innerText || '')
                                .replace(/\\s+/g, ' ')
                                .trim()
                                .substring(0, 300),
                            isVisible:
                                style.display !== 'none' &&
                                style.visibility !== 'hidden' &&
                                parseFloat(style.opacity || '1') > 0 &&
                                rect.width > 0 &&
                                rect.height > 0
                        });
                        current = current.parentElement;
                    }
                    return hierarchy;
                }

                return elements
                    .filter(el => {
                        const style = window.getComputedStyle(el)
                        const rect = el.getBoundingClientRect();
                        const visible =
                            style.display !== 'none' &&
                            style.visibility !== 'hidden' &&
                            style.opacity !== '0' &&
                            el.offsetWidth > 0 &&
                            el.offsetHeight > 0

                        const inViewport =
                            rect.top < window.innerHeight &&
                            rect.bottom > 0 &&
                            rect.left < window.innerWidth &&
                            rect.right > 0;

                        return visible && !el.disabled && (inViewport || includeOffScreen)   
                    })
                    .map(el => {
                        const hierarchy = getElementHierarchy(el, 3);
                        const rect = el.getBoundingClientRect()
                        
                        const inViewport =
                            rect.bottom > 0 &&
                            rect.right > 0 &&
                            rect.top < window.innerHeight &&
                            rect.left < window.innerWidth

                        const scrollInfo = getScrollInfo(el)

                        let isTopMost = false;
                        let isObstructed = false;
                        let obstruction = null;

                        if (inViewport) {
                            const centerX = rect.left + rect.width / 2;
                            const centerY = rect.top + rect.height / 2;

                            const topElement = document.elementFromPoint(
                                centerX,
                                centerY
                            );

                            isTopMost =
                                topElement === el ||
                                (topElement !== null && el.contains(topElement));

                            isObstructed = !isTopMost;

                            if (isObstructed && topElement) {
                                const style = window.getComputedStyle(topElement);

                                obstruction = {
                                    tag: topElement.tagName.toLowerCase(),
                                    id: topElement.id || "",
                                    text: (topElement.innerText || "")
                                        .replace(/\s+/g, " ")
                                        .trim()
                                        .substring(0, 100),
                                    position: style.position,
                                    zIndex: style.zIndex
                                };
                            }
                        }
                        
                        let modalDepth = 0
                        let parent = el.parentElement
                        while (parent) {
                            const cls =
                                (parent.className || '').toString().toLowerCase()
                            const role =
                                (parent.getAttribute('role') || '').toLowerCase()
                            if (
                                cls.includes('modal') ||
                                cls.includes('dialog') ||
                                role === 'dialog'
                            ) {
                                modalDepth++
                            }
                            parent = parent.parentElement
                        }

                        // ========================================
                        // CARD / CONTAINER CONTEXT EXTRACTION
                        // Prefer nearest section label over panel header.
                        // Footer actions use the panel header instead.
                        // ========================================
                        let cardTitle = ""
                        let cardText = ""
                        let containerId = ""

                        const HEADER_SELECTOR =
                            'h1,h2,h3,h4,h5,h6,[role="heading"],header,[class*="semibold"][class*="uppercase"]'

                        const isSectionHeader = (node) => {
                            if (!node || node.nodeType !== 1) return false
                            const tag = node.tagName.toLowerCase()
                            if (
                                ['h1','h2','h3','h4','h5','h6','header']
                                    .includes(tag)
                            ) {
                                return true
                            }
                            if (
                                (node.getAttribute('role') || '')
                                    .toLowerCase() === 'heading'
                            ) {
                                return true
                            }
                            const cls =
                                (node.className || '').toString()
                            return (
                                cls.includes('semibold') ||
                                cls.includes('uppercase')
                            )
                        }

                        const titleFrom = (node) => {
                            const t = (
                                node.innerText ||
                                node.textContent ||
                                ''
                            ).trim()
                            if (!t || t.length > 120) return ""
                            return t.split('\\n')[0].trim()
                        }

                        const findPanelHeader = (node) => {
                            const panel =
                                node.closest(
                                    '[role="dialog"], aside, [class*="drawer"], [class*="modal"], [class*="fixed"]'
                                ) ||
                                node.closest('form')?.parentElement
                            if (!panel) return ""
                            const header = panel.querySelector(
                                ':scope > header, header, h1, h2'
                            )
                            return header ? titleFrom(header) : ""
                        }

                        const findNearestCardTitle = (node) => {

                            // Check whether the element belongs to a tab.
                            const parentTab = node.closest(
                                '[role="tab"]'
                            );

                            if (parentTab && parentTab !== node) {
                                // Extract only the tab's own text,
                                // excluding nested controls such as Remove buttons.
                                const tabText = Array.from(parentTab.childNodes)
                                    .filter(child =>
                                        child.nodeType === Node.TEXT_NODE
                                    )
                                    .map(child => child.textContent || '')
                                    .join(' ')
                                    .replace(/\\u00A0/g, ' ')
                                    .replace(/\\s+/g, ' ')
                                    .trim();
                                if (tabText) {
                                    return tabText;
                                }
                            }

                            // Footer / dialog chrome → panel title
                            if (node.closest('footer')) {
                                return findPanelHeader(node)
                            }

                            let current = node
                            while (
                                current &&
                                current !== document.body
                            ) {
                                let sibling =
                                    current.previousElementSibling
                                while (sibling) {
                                    if (isSectionHeader(sibling)) {
                                        const t = titleFrom(sibling)
                                        if (t) return t
                                    }
                                    const headers =
                                        sibling.querySelectorAll(
                                            HEADER_SELECTOR
                                        )
                                    for (
                                        let i = headers.length - 1;
                                        i >= 0;
                                        i--
                                    ) {
                                        const t = titleFrom(
                                            headers[i]
                                        )
                                        if (t) return t
                                    }
                                    sibling =
                                        sibling.previousElementSibling
                                }
                                current = current.parentElement
                            }

                            return findPanelHeader(node)
                        }

                        cardTitle = findNearestCardTitle(el)

                        // Find nearest meaningful container
                        let container =
                            el.closest(
                                '[class*="Card"], [class*="card"], article, section, [role="group"], table, tr, [class*="semibold"][class*="uppercase"]'
                            )

                        // Fallback: walk up until we find a reasonably sized container
                        if (!container) {
                            let current = el.parentElement
                            while (current) {
                                const textLength =
                                    (current.innerText || "").trim().length
                                if (
                                    textLength > 5 &&
                                    textLength < 2000
                                ) {
                                    container = current
                                    break
                                }
                                current = current.parentElement
                            }
                        }

                        if (container) {
                            containerId =
                                container.id || ""

                            // ------------------------------------
                            // Entire container text
                            // ------------------------------------

                            cardText =
                                container.innerText?.trim() || ""
                            // Prevent huge payloads
                            if (cardText.length > 1000) {
                                cardText =
                                    cardText.substring(0, 1000)
                            }
                        }

                        // ========================================
                        // CHECKBOX / RADIO LABEL EXTRACTION
                        // ========================================
                        let associatedLabelText = ""

                        if (
                            el.tagName.toLowerCase() === 'input' &&
                            ['checkbox', 'radio'].includes(el.type)
                        ) {

                            // ========================================
                            // 1. Input wrapped inside label
                            // ========================================
                            const wrappingLabel = el.closest('label')

                            if (wrappingLabel) {

                                associatedLabelText =
                                    wrappingLabel.innerText?.trim() || ''
                            }


                            // ========================================
                            // 2. Explicit label using for/id
                            // ========================================
                            if (!associatedLabelText && el.id) {

                                const explicitLabel =
                                    document.querySelector(
                                        `label[for="${el.id}"]`
                                    )

                                if (explicitLabel) {

                                    associatedLabelText =
                                        explicitLabel.innerText?.trim() || ''
                                }
                            }


                            // ========================================
                            // 3. Label in the same field container
                            //
                            // Example:
                            //
                            // <div>
                            //     <label>Primary Email</label>
                            //     <div>
                            //         <input type="checkbox">
                            //     </div>
                            // </div>
                            // ========================================
                            if (!associatedLabelText) {

                                let parent = el.parentElement

                                let levels = 0

                                while (
                                    parent &&
                                    parent !== document.body &&
                                    levels < 5
                                ) {

                                    // Look for a label that is a direct
                                    // child of this container
                                    const label =
                                        Array.from(parent.children)
                                            .find(child =>
                                                child.tagName.toLowerCase() === 'label'
                                            )

                                    if (label) {

                                        associatedLabelText =
                                            label.innerText?.trim() || ''

                                        if (associatedLabelText) {
                                            break
                                        }
                                    }

                                    parent = parent.parentElement
                                    levels++
                                }
                            }
                        }

                        // ========================================
                        // TABLE ROW CHECKBOX IDENTIFICATION
                        // ========================================

                        let tableRowText = ""
                        let tableRowCells = []

                        if (
                            el.tagName.toLowerCase() === 'input' &&
                            ['checkbox', 'radio'].includes(el.type)
                        ) {

                            // Find the nearest table row
                            const tableRow = el.closest('tr')

                            if (tableRow) {

                                // Extract text from direct table cells
                                tableRowCells = Array.from(
                                    tableRow.querySelectorAll(':scope > td')
                                )
                                .map(cell => cell.innerText?.trim() || '')
                                .filter(text => text.length > 0)

                                // Combine row values
                                tableRowText = tableRowCells.join(' | ')

                                // Fallback when checkbox has no label
                                if (!associatedLabelText) {

                                    associatedLabelText = tableRowText
                                }
                            }
                        }

                        return {
                            tag: el.tagName.toLowerCase(),
                            text:
                                associatedLabelText ||
                                (
                                    el.tagName.toLowerCase() === 'button'
                                        ? el.textContent?.trim()
                                        : el.innerText?.trim()
                                ) ||
                                el.getAttribute('aria-label') ||
                                (
                                    el.getAttribute('aria-labelledby')
                                        ? document.getElementById(
                                            el.getAttribute('aria-labelledby')
                                        )?.innerText?.trim()
                                        : ''
                                ) ||
                                el.getAttribute('alt') ||
                                el.getAttribute('placeholder') ||
                                el.getAttribute('value') ||
                                el.getAttribute('title') ||
                                '',
                            labelText: associatedLabelText || '',
                            directText:
                                Array.from(el.childNodes)
                                    .filter(
                                        n => n.nodeType === Node.TEXT_NODE
                                    )
                                    .map(n => (n.textContent || '').trim())
                                    .join(' ')
                                    .trim(),
                                    
                            // NEW CONTEXT FIELDS
                            cardTitle: cardTitle,
                            cardText: cardText,
                            containerId: containerId,
                            tableRowText: tableRowText,
                            tableRowCells: tableRowCells,
                            id: el.id || '',
                            class: (el.className || '').toString(),
                            type:
                                el.tagName.toLowerCase() === 'button'
                                    ? (el.getAttribute('type') || '')
                                    : (el.type || ''),
                            alt: el.getAttribute('alt') || '',
                            ariaLabel: el.getAttribute('aria-label') || '',
                            ariaLabelledBy:
                                el.getAttribute('aria-labelledby') || '',
                            placeholder:
                                el.getAttribute('placeholder') || '',
                            name: el.getAttribute('name') || '',
                            role: el.getAttribute('role') || '',
                            forAttr:
                                el.getAttribute('for') || '',
                            value: el.value || '',
                            title:
                                el.getAttribute('title') || '',
                            onclick:
                                el.getAttribute('onclick') || '',
                            datatestid: el.getAttribute('data-testid') || '',
                            datatest: el.getAttribute('data-test') || '',
                            dataqa: el.getAttribute('data-qa') || '',
                            datacy: el.getAttribute('data-cy') || '',
                            href: el.getAttribute('href') || '',
                            top: rect.top,
                            left: rect.left,
                            width: rect.width,
                            height: rect.height,
                            zIndex:
                                parseInt(
                                    window.getComputedStyle(el).zIndex
                                ) || 0,
                            inViewport:inViewport,
                            isObstructed:isObstructed,
                            obstruction:obstruction,
                            scrollInfo:scrollInfo,
                            isTopMost:isTopMost,
                            modalDepth:modalDepth,
                            hierarchy: getElementHierarchy(el, 3)
                        }
                    })
                    .filter(el =>
                        el.text ||
                        el.tag === 'button' ||
                        el.tag === 'img' ||
                        (
                            el.tag === 'input' &&
                            ['submit', 'button', 'radio', 'checkbox']
                                .includes(el.type)
                        ) ||
                        el.role === 'button' ||
                        el.onclick
                    )
                }
        """
        
        javascript = javascript.replace(
            "{SCROLL_UTILS_JS}",
            SCROLL_UTILS_JS
        )
        
        return self.page.locator(selector).evaluate_all(
            javascript,
            includeOffScreen
        )

    # Typable elements
    def get_input_elements(self):
        selector = """
            input,
            textarea
        """

        javascript = """
            elements => {
                {SCROLL_UTILS_JS}
                function getElementHierarchy(el, maxParents = 3) {
                    const hierarchy = [];
                    let current = el.parentElement;
                    for (let level = 1; level <= maxParents && current; level++) {
                        const rect = current.getBoundingClientRect();
                        const style = window.getComputedStyle(current);
                        hierarchy.push({
                            level,
                            tag: current.tagName.toLowerCase(),
                            id: current.id || '',
                            className:
                                typeof current.className === 'string'
                                    ? current.className
                                    : '',
                            role: current.getAttribute('role') || '',
                            ariaLabel: current.getAttribute('aria-label') || '',
                            name: current.getAttribute('name') || '',
                            dataTestId: current.getAttribute('data-testid') || '',
                            dataCy: current.getAttribute('data-cy') || '',
                            text: (current.innerText || '')
                                .replace(/\\s+/g, ' ')
                                .trim()
                                .substring(0, 300),
                            isVisible:
                                style.display !== 'none' &&
                                style.visibility !== 'hidden' &&
                                parseFloat(style.opacity || '1') > 0 &&
                                rect.width > 0 &&
                                rect.height > 0
                        });
                        current = current.parentElement;
                    }
                    return hierarchy;
                }

                function normalizeText(text) {
                    return (text || '')
                        .replace(/\\u00A0/g, ' ')
                        .replace(/\\s+/g, ' ')
                        .trim();
                }

                function getLabel(el) {
                    // Explicit label: <label for="id">
                    if (el.id) {
                        const explicitLabel =
                            document.querySelector(
                                `label[for="${el.id}"]`
                            );

                        if (explicitLabel) {
                            return normalizeText(
                                explicitLabel.textContent
                            );
                        }
                    }
                    
                    const hierarchy = getElementHierarchy(el, 3);
                    // Wrapped label:
                    // <label>Username <input></label>
                    const wrappingLabel =
                        el.closest("label");

                    if (wrappingLabel) {
                        return normalizeText(
                            wrappingLabel.textContent
                        );
                    }

                    // Search parent containers
                    let container = el.parentElement;
                    while (container) {
                        const label =
                            container.querySelector(
                                "label, label span, .label, .field-label"
                            );

                        if (label) {
                            return normalizeText(
                                label.textContent
                            );
                        }

                        container =
                            container.parentElement;
                    }

                    // Aria label fallback
                    const ariaLabel =
                        el.getAttribute("aria-label");

                    if (ariaLabel) {
                        return normalizeText(
                            ariaLabel
                        );
                    }

                    // Placeholder fallback
                    const placeholder =
                        el.getAttribute("placeholder");

                    if (placeholder) {
                        return normalizeText(
                            placeholder
                        );
                    }

                    return "";
                }

                return elements
                    .filter(el => {

                        const style =
                            window.getComputedStyle(el);

                        return (
                            style.display !== 'none' &&
                            style.visibility !== 'hidden' &&
                            el.offsetWidth > 0 &&
                            el.offsetHeight > 0
                        );
                    })
                    .map(el => {

                        const rect =
                            el.getBoundingClientRect();

                        const inViewport =
                            rect.bottom > 0 &&
                            rect.right > 0 &&
                            rect.top < window.innerHeight &&
                            rect.left < window.innerWidth;

                        let isTopMost = false;
                        let isObstructed = false;
                        let obstruction = null;

                        if (inViewport) {
                            const centerX = rect.left + rect.width / 2;
                            const centerY = rect.top + rect.height / 2;

                            const topElement = document.elementFromPoint(
                                centerX,
                                centerY
                            );

                            isTopMost =
                                topElement === el ||
                                (topElement !== null && el.contains(topElement));

                            isObstructed = !isTopMost;

                            if (isObstructed && topElement) {
                                const style = window.getComputedStyle(topElement);

                                obstruction = {
                                    tag: topElement.tagName.toLowerCase(),
                                    id: topElement.id || "",
                                    text: (topElement.innerText || "")
                                        .replace(/\s+/g, " ")
                                        .trim()
                                        .substring(0, 100),
                                    position: style.position,
                                    zIndex: style.zIndex
                                };
                            }
                        }

                        const scrollInfo =
                            getScrollInfo(el);

                        let containerId = "";
                        let depth = 0;
                        let maxDepth = 4;
                        let container =
                            el.parentElement;

                        while (container && depth < maxDepth) {

                            if (container.id &&!["root","app","spa-root","main","content"].includes(container.id.toLowerCase())) 
                            {
                                containerId =
                                    container.id;
                                break;
                            }

                            container =
                                container.parentElement;
                            depth++;
                        }

                        return {
                            tag:el.tagName.toLowerCase(),
                            type:
                                el.tagName.toLowerCase() === 'button'
                                    ? (el.getAttribute('type') || '')
                                    : (el.type || ''),
                            label:getLabel(el),
                            placeholder:el.getAttribute("placeholder") || "",
                            ariaLabel:el.getAttribute("aria-label") || "",
                            ariaLabelledBy:el.getAttribute("aria-labelledby") || "",
                            id:el.id || "",
                            name:el.name || "",
                            class:(el.className || "").toString(),
                            value:el.value || "",
                            containerId:containerId,
                            top:rect.top,
                            left:rect.left,
                            width:rect.width,
                            height:rect.height,
                            inViewport:inViewport,
                            isObstructed:isObstructed,
                            obstruction:obstruction,
                            scrollInfo:scrollInfo,
                            isTopMost:isTopMost,
                            hierarchy: getElementHierarchy(el, 3)
                        };
                    });
            }
        """

        javascript = javascript.replace(
            "{SCROLL_UTILS_JS}",
            SCROLL_UTILS_JS
        )
        
        return self.page.locator(selector).evaluate_all(
            javascript
        )

    # Dropdown elements
    #def get_dropdown_elements(self):
    #    selector = "select"
    #    return self._get_elements(selector)

    def get_select_elements(self):
        selector = """
        select,
        input[placeholder*="select" i],
        div[class~='dropdown-list'] input,
        div[class~='dropdown-list'] div input
        """

        javascript = """
            elements => {
                {SCROLL_UTILS_JS}
                function getElementHierarchy(el, maxParents = 3) {
                    const hierarchy = [];
                    let current = el.parentElement;
                    for (let level = 1; level <= maxParents && current; level++) {
                        const rect = current.getBoundingClientRect();
                        const style = window.getComputedStyle(current);
                        hierarchy.push({
                            level,
                            tag: current.tagName.toLowerCase(),
                            id: current.id || '',
                            className:
                                typeof current.className === 'string'
                                    ? current.className
                                    : '',
                            role: current.getAttribute('role') || '',
                            ariaLabel: current.getAttribute('aria-label') || '',
                            name: current.getAttribute('name') || '',
                            dataTestId: current.getAttribute('data-testid') || '',
                            dataCy: current.getAttribute('data-cy') || '',
                            text: (current.innerText || '')
                                .replace(/\s+/g, ' ')
                                .trim()
                                .substring(0, 300),
                            isVisible:
                                style.display !== 'none' &&
                                style.visibility !== 'hidden' &&
                                parseFloat(style.opacity || '1') > 0 &&
                                rect.width > 0 &&
                                rect.height > 0
                        });
                        current = current.parentElement;
                    }
                    return hierarchy;
                }
                return elements
                    .filter(el => {
                        const style = window.getComputedStyle(el)
                        const rect = el.getBoundingClientRect();
                        const visible =
                            style.display !== 'none' &&
                            style.visibility !== 'hidden' &&
                            style.opacity !== '0' &&
                            el.offsetWidth > 0 &&
                            el.offsetHeight > 0

                        const inViewport =
                            rect.top < window.innerHeight &&
                            rect.bottom > 0 &&
                            rect.left < window.innerWidth &&
                            rect.right > 0;

                        return (visible && !el.disabled) || inViewport
                    })
                    .map(el => {
                        const hierarchy = getElementHierarchy(el, 3);
                        const rect = el.getBoundingClientRect()
                        const inViewport =
                            rect.bottom > 0 &&
                            rect.right > 0 &&
                            rect.top < window.innerHeight &&
                            rect.left < window.innerWidth;

                        let isTopMost = false;
                        let isObstructed = false;
                        let obstruction = null;

                        if (inViewport) {
                            const centerX = rect.left + rect.width / 2;
                            const centerY = rect.top + rect.height / 2;

                            const topElement = document.elementFromPoint(
                                centerX,
                                centerY
                            );

                            isTopMost =
                                topElement === el ||
                                (topElement !== null && el.contains(topElement));

                            isObstructed = !isTopMost;

                            if (isObstructed && topElement) {
                                const style = window.getComputedStyle(topElement);

                                obstruction = {
                                    tag: topElement.tagName.toLowerCase(),
                                    id: topElement.id || "",
                                    text: (topElement.innerText || "")
                                        .replace(/\s+/g, " ")
                                        .trim()
                                        .substring(0, 100),
                                    position: style.position,
                                    zIndex: style.zIndex
                                };
                            }
                        }
                        
                        const scrollInfo = getScrollInfo(el)

                        let modalDepth = 0
                        let parent = el.parentElement
                        while (parent) {
                            const cls =
                                (parent.className || '').toString().toLowerCase()
                            const role =
                                (parent.getAttribute('role') || '').toLowerCase()
                            if (
                                cls.includes('modal') ||
                                cls.includes('dialog') ||
                                role === 'dialog'
                            ) {
                                modalDepth++
                            }
                            parent = parent.parentElement
                        }

                        // ========================================
                        // CARD / CONTAINER CONTEXT EXTRACTION
                        // Prefer nearest section label over panel header.
                        // Footer actions use the panel header instead.
                        // ========================================
                        let cardTitle = ""
                        let cardText = ""
                        let containerId = ""

                        const HEADER_SELECTOR =
                            'h1,h2,h3,h4,h5,h6,[role="heading"],header,[class*="semibold"][class*="uppercase"]'

                        const isSectionHeader = (node) => {
                            if (!node || node.nodeType !== 1) return false
                            const tag = node.tagName.toLowerCase()
                            if (
                                ['h1','h2','h3','h4','h5','h6','header']
                                    .includes(tag)
                            ) {
                                return true
                            }
                            if (
                                (node.getAttribute('role') || '')
                                    .toLowerCase() === 'heading'
                            ) {
                                return true
                            }
                            const cls =
                                (node.className || '').toString()
                            return (
                                cls.includes('semibold') ||
                                cls.includes('uppercase')
                            )
                        }

                        const titleFrom = (node) => {
                            const t = (
                                node.innerText ||
                                node.textContent ||
                                ''
                            ).trim()
                            if (!t || t.length > 120) return ""
                            return t.split('\\n')[0].trim()
                        }

                        const findPanelHeader = (node) => {
                            const panel =
                                node.closest(
                                    '[role="dialog"], aside, [class*="drawer"], [class*="modal"], [class*="fixed"]'
                                ) ||
                                node.closest('form')?.parentElement
                            if (!panel) return ""
                            const header = panel.querySelector(
                                ':scope > header, header, h1, h2'
                            )
                            return header ? titleFrom(header) : ""
                        }

                        const findNearestCardTitle = (node) => {
                            // Footer / dialog chrome → panel title
                            if (node.closest('footer')) {
                                return findPanelHeader(node)
                            }

                            let current = node
                            while (
                                current &&
                                current !== document.body
                            ) {
                                let sibling =
                                    current.previousElementSibling
                                while (sibling) {
                                    if (isSectionHeader(sibling)) {
                                        const t = titleFrom(sibling)
                                        if (t) return t
                                    }
                                    const headers =
                                        sibling.querySelectorAll(
                                            HEADER_SELECTOR
                                        )
                                    for (
                                        let i = headers.length - 1;
                                        i >= 0;
                                        i--
                                    ) {
                                        const t = titleFrom(
                                            headers[i]
                                        )
                                        if (t) return t
                                    }
                                    sibling =
                                        sibling.previousElementSibling
                                }
                                current = current.parentElement
                            }

                            return findPanelHeader(node)
                        }

                        cardTitle = findNearestCardTitle(el)

                        // Find nearest meaningful container
                        let container =
                            el.closest(
                                '[class*="Card"], [class*="card"], article, section, [role="group"], table, tr, [class*="semibold"][class*="uppercase"]'
                            )

                        // Fallback: walk up until we find a reasonably sized container
                        if (!container) {
                            let current = el.parentElement
                            while (current) {
                                const textLength =
                                    (current.innerText || "").trim().length
                                if (
                                    textLength > 5 &&
                                    textLength < 2000
                                ) {
                                    container = current
                                    break
                                }
                                current = current.parentElement
                            }
                        }

                        if (container) {
                            containerId =
                                container.id || ""

                            // ------------------------------------
                            // Entire container text
                            // ------------------------------------

                            cardText =
                                container.innerText?.trim() || ""
                            // Prevent huge payloads
                            if (cardText.length > 1000) {
                                cardText =
                                    cardText.substring(0, 1000)
                            }
                        }

                        // ========================================
                        // ASSOCIATED LABEL EXTRACTION
                        // ========================================

                        let associatedLabelText = "";

                        const normalizeText = (text) => {
                            return (text || "")
                                .replace(/\u00A0/g, " ")
                                .replace(/\s+/g, " ")
                                .trim();
                        };

                        const isVisible = (node) => {
                            if (!node) return false;

                            const style = window.getComputedStyle(node);

                            return (
                                style.display !== "none" &&
                                style.visibility !== "hidden" &&
                                node.getBoundingClientRect().width > 0 &&
                                node.getBoundingClientRect().height > 0
                            );
                        };


                        // ----------------------------------------
                        // 1. Native associated labels
                        // Works for:
                        // <label for="source">
                        // <select id="source">
                        // ----------------------------------------

                        if (el.labels && el.labels.length > 0) {

                            const visibleLabels =
                                Array.from(el.labels)
                                    .filter(label => isVisible(label));

                            if (visibleLabels.length > 0) {

                                associatedLabelText =
                                    normalizeText(
                                        visibleLabels[0].textContent
                                    );

                            } else {

                                // Fallback if associated label is hidden
                                associatedLabelText =
                                    normalizeText(
                                        el.labels[0].textContent
                                    );
                            }
                        }


                        // ----------------------------------------
                        // 2. Explicit label in the same form
                        // ----------------------------------------
                        const invalidIds = ['id', 'input', 'element', 'name']
                        if (!associatedLabelText && el.id && !invalidIds.includes(el.id)) {

                            const form =
                                el.closest("form");

                            const searchRoot =
                                form || el.parentElement || document;

                            const labels =
                                Array.from(
                                    searchRoot.querySelectorAll("label")
                                );

                            const matchingLabel =
                                labels.find(label =>
                                    label.getAttribute("for") === el.id &&
                                    isVisible(label)
                                );

                            if (matchingLabel) {

                                associatedLabelText =
                                    normalizeText(
                                        matchingLabel.textContent
                                    );

                            }
                        }


                        // ----------------------------------------
                        // 3. Label wrapping the element
                        // ----------------------------------------

                        if (!associatedLabelText) {

                            const wrappingLabel =
                                el.closest("label");

                            if (wrappingLabel) {

                                associatedLabelText =
                                    normalizeText(
                                        wrappingLabel.textContent
                                    );

                            }
                        }


                        // ----------------------------------------
                        // 4. Label inside the immediate parent
                        // ----------------------------------------

                        if (!associatedLabelText && el.parentElement) {

                            const parentLabel =
                                Array.from(
                                    el.parentElement.querySelectorAll(
                                        "label"
                                    )
                                ).find(label => isVisible(label));

                            if (parentLabel) {

                                associatedLabelText =
                                    normalizeText(
                                        parentLabel.textContent
                                    );

                            }
                        }


                        // ----------------------------------------
                        // 5. Search nearby parent containers
                        // ----------------------------------------

                        if (!associatedLabelText) {

                            let current =
                                el.parentElement;

                            let levels = 0;

                            while (
                                current &&
                                current !== document.body &&
                                levels < 5
                            ) {

                                const labels =
                                    Array.from(
                                        current.querySelectorAll("label")
                                    );

                                const visibleLabel =
                                    labels.find(label => {

                                        if (!isVisible(label)) {
                                            return false;
                                        }

                                        const labelFor =
                                            label.getAttribute("for");

                                        // Prefer matching "for" attribute
                                        if (
                                            el.id &&
                                            labelFor === el.id
                                        ) {
                                            return true;
                                        }

                                        return true;
                                    });

                                if (visibleLabel) {

                                    associatedLabelText =
                                        normalizeText(
                                            visibleLabel.textContent
                                        );

                                    break;
                                }

                                current =
                                    current.parentElement;

                                levels++;
                            }
                        }


                        // ----------------------------------------
                        // 6. ARIA fallbacks
                        // ----------------------------------------

                        if (!associatedLabelText) {

                            const ariaLabelledBy =
                                el.getAttribute(
                                    "aria-labelledby"
                                );

                            if (ariaLabelledBy) {

                                associatedLabelText =
                                    ariaLabelledBy
                                        .split(/\s+/)
                                        .map(id => {

                                            const node =
                                                document.getElementById(id);

                                            return normalizeText(
                                                node?.textContent
                                            );

                                        })
                                        .filter(Boolean)
                                        .join(" ");
                            }
                        }

                        if (!associatedLabelText) {

                            associatedLabelText =
                                normalizeText(
                                    el.getAttribute("aria-label")
                                );
                        }

                        // ========================================
                        // RETURN ELEMENT DATA
                        // ========================================

                        const excludedIds = ['id', 'input', 'element', 'name']
                        return {
                            tag: el.tagName.toLowerCase(),
                            text:
                                associatedLabelText ||
                                (
                                    el.tagName.toLowerCase() === 'button'
                                        ? el.textContent?.trim()
                                        : el.innerText?.trim()
                                ) ||
                                el.getAttribute('aria-label') ||
                                (
                                    el.getAttribute('aria-labelledby')
                                        ? el.getAttribute('aria-labelledby')
                                            .split(/\s+/)
                                            .map(id => {
                                                const node =
                                                    document.getElementById(id);
                                                return node
                                                    ? node.textContent
                                                    : '';
                                            })
                                            .join(' ')
                                            .trim()
                                        : ''
                                ) ||
                                el.getAttribute('alt') ||
                                el.getAttribute('placeholder') ||
                                el.getAttribute('value') ||
                                el.getAttribute('title') ||
                                '',
                            labelText: associatedLabelText || '',
                            directText:
                                Array.from(el.childNodes)
                                    .filter(
                                        n => n.nodeType === Node.TEXT_NODE
                                    )
                                    .map(n => (n.textContent || '').trim())
                                    .join(' ')
                                    .trim(),
                                    
                            // NEW CONTEXT FIELDS
                            cardTitle: cardTitle,
                            cardText: cardText,
                            containerId: containerId,
                            id: el.id && !excludedIds.includes(el.id) ? el.id : '',
                            class: (el.className || '').toString(),
                            type: el.tagName.toLowerCase() === 'button'
                                ? (el.getAttribute('type') || '')
                                : (el.type || ''),
                            alt: el.getAttribute('alt') || '',
                            ariaLabel: el.getAttribute('aria-label') || '',
                            ariaLabelledBy:
                                el.getAttribute('aria-labelledby') || '',
                            placeholder:
                                el.getAttribute('placeholder') || '',
                            name: el.getAttribute('name') && !excludedIds.includes(el.getAttribute('name')) ? el.getAttribute('name') : '',
                            role: el.getAttribute('role') || '',
                            forAttr:
                                el.getAttribute('for') || '',
                            value: el.value || '',
                            title:
                                el.getAttribute('title') || '',
                            onclick:
                                el.getAttribute('onclick') || '',
                            datatestid: el.getAttribute('data-testid') || '',
                            datatest: el.getAttribute('data-test') || '',
                            dataqa: el.getAttribute('data-qa') || '',
                            datacy: el.getAttribute('data-cy') || '',
                            href: el.getAttribute('href') || '',
                            top: rect.top,
                            left: rect.left,
                            width: rect.width,
                            height: rect.height,
                            zIndex:
                                parseInt(
                                    window.getComputedStyle(el).zIndex
                                ) || 0,
                            isTopMost:isTopMost,
                            inViewport:inViewport,
                            isObstructed:isObstructed,
                            obstruction:obstruction,
                            scrollInfo:scrollInfo,
                            modalDepth:modalDepth,
                            hierarchy: getElementHierarchy(el, 3)
                        }
                    })
                    .filter(el =>
                        el.text ||
                        el.tag === 'li' ||
                        el.tag === 'Select' ||
                        (
                            el.tag === 'input' &&
                            ['submit', 'button', 'radio', 'checkbox']
                                .includes(el.type)
                        ) ||
                        el.type === 'option' ||
                        el.onclick
                    )
                
            }
        """
        javascript = javascript.replace(
            "{SCROLL_UTILS_JS}",
            SCROLL_UTILS_JS
        )
        
        return self.page.locator(selector).evaluate_all(
            javascript
        )

    # Table elements
    def get_tables(self):
        selector = "table"

        return self.page.locator(selector).evaluate_all("""
            tables => {
                function normalizeText(value) {
                    return (value || '')
                        .replace(/\\u00A0/g, ' ')
                        .replace(/\\s+/g, ' ')
                        .trim();
                }

                function isVisible(element) {
                    const style = window.getComputedStyle(element);
                    return (
                        style.display !== 'none' &&
                        style.visibility !== 'hidden' &&
                        element.offsetWidth > 0 &&
                        element.offsetHeight > 0
                    );
                }

                function getTableName(table) {
                    // --------------------------------------------------
                    // 1. aria-label
                    // --------------------------------------------------
                    const ariaLabel =
                        normalizeText(
                            table.getAttribute('aria-label')
                        );
                    if (ariaLabel) {
                        return ariaLabel;
                    }

                    // --------------------------------------------------
                    // 2. aria-labelledby
                    // --------------------------------------------------
                    const ariaLabelledBy =
                        table.getAttribute('aria-labelledby');

                    if (ariaLabelledBy) {
                        const labelledElement =
                            document.getElementById(
                                ariaLabelledBy
                            );
                        const labelledText =
                            normalizeText(
                                labelledElement?.innerText
                            );
                        if (labelledText) {
                            return labelledText;
                        }
                    }

                    // --------------------------------------------------
                    // 3. caption
                    // --------------------------------------------------
                    const caption =
                        table.querySelector('caption');
                    const captionText =
                        normalizeText(
                            caption?.innerText
                        );
                    if (captionText) {
                        return captionText;
                    }

                    // --------------------------------------------------
                    // 4. Search ancestor containers
                    // --------------------------------------------------
                    let currentElement =
                        table.parentElement;
                    let depth = 0;
                    const maxDepth = 8;
                    while (
                        currentElement &&
                        depth < maxDepth
                    ) {
                        // ---------------------------------------------
                        // Search heading elements
                        // ---------------------------------------------
                        const heading =
                            currentElement.querySelector(
                                'h1, h2, h3, h4, h5, h6, [role="heading"]'
                            );
                        const headingText =
                            normalizeText(
                                heading?.innerText
                            );
                        if (headingText) {
                            return headingText;
                        }

                        // ---------------------------------------------
                        // Search preceding header
                        // ---------------------------------------------
                        const precedingHeader =
                            currentElement.querySelector(
                                ':scope > header'
                            );

                        if (precedingHeader) {
                            const headerText =
                                normalizeText(
                                    precedingHeader.innerText
                                );
                            if (headerText) {
                                return headerText;
                            }
                        }

                        // ---------------------------------------------
                        // Search previous sibling header
                        // ---------------------------------------------
                        let previousSibling =
                            currentElement.previousElementSibling;

                        while (previousSibling) {
                            if (
                                previousSibling.tagName
                                    .toLowerCase()
                                === 'header'
                            ) {
                                const headerText =
                                    normalizeText(
                                        previousSibling.innerText
                                    );
                                if (headerText) {
                                    return headerText;
                                }
                            }
                            previousSibling =
                                previousSibling.previousElementSibling;
                        }
                        currentElement =
                            currentElement.parentElement;

                        depth++;
                    }
                    return '';
                }

                function getHeaders(table) {

                    const headerElements =
                        Array.from(
                            table.querySelectorAll('thead th, thead td')
                        );

                    if (headerElements.length > 0) {
                        return headerElements.map(
                            cell => normalizeText(cell.innerText)
                        );
                    }

                    const firstRow =
                        table.querySelector('tr');

                    if (!firstRow) {
                        return [];
                    }

                    const firstRowCells =
                        Array.from(
                            firstRow.querySelectorAll('th, td')
                        );

                    const hasHeaderCells =
                        firstRowCells.some(
                            cell => cell.tagName.toLowerCase() === 'th'
                        );

                    if (!hasHeaderCells) {
                        return [];
                    }

                    return firstRowCells.map(
                        cell => normalizeText(cell.innerText)
                    );
                }

                function getRows(table, headers) {

                    const rowElements =
                        Array.from(
                            table.querySelectorAll('tbody tr')
                        );

                    const rows =
                        rowElements.length > 0
                            ? rowElements
                            : Array.from(
                                table.querySelectorAll('tr')
                            );

                    return rows
                        .filter(row => isVisible(row))
                        .map((row, rowIndex) => {

                            const cells =
                                Array.from(
                                    row.querySelectorAll(':scope > th, :scope > td')
                                );
                            
                            const cellValues =
                                cells.map(
                                    cell => normalizeText(cell.innerText)
                                );

                            const cellMap = {};

                            headers.forEach((header, index) => {
                                if (!header) {
                                    return;
                                }

                                cellMap[header] =
                                    cellValues[index] || '';
                            });

                            const actionElements =
                                Array.from(
                                    row.querySelectorAll(
                                        'button, a, [role="button"]'
                                    )
                                ).filter(action => isVisible(action));

                            const actions = actionElements.map(action => {

                                const title =
                                    normalizeText(
                                        action.getAttribute('title')
                                    );

                                const ariaLabel =
                                    normalizeText(
                                        action.getAttribute('aria-label')
                                    );

                                const text =
                                    normalizeText(
                                        action.innerText
                                    );

                                return {
                                    name: title || ariaLabel || text,
                                    title: title,
                                    ariaLabel: ariaLabel,
                                    text: text,
                                    tag: action.tagName.toLowerCase()
                                };
                            }).filter(action => action.name);

                            return {
                                index: rowIndex,
                                values: cellValues,
                                cells: cellMap,
                                actions: actions
                            };
                        });
                }

                return tables
                    .filter(table => isVisible(table))
                    .map((table, tableIndex) => {

                        const headers = getHeaders(table);

                        return {
                            index: tableIndex,
                            name: getTableName(table),
                            id: table.id || '',
                            caption: normalizeText(
                                table.querySelector('caption')?.innerText
                            ),
                            ariaLabel: normalizeText(
                                table.getAttribute('aria-label')
                            ),
                            headers: headers,
                            rows: getRows(table, headers)
                        };
                    });
            }
        """)

    # Common reusable method
    def _get_elements(self, selector):
        elements = []
        locators = self.page.locator(selector)
        count = locators.count()
        for i in range(count):
            el = locators.nth(i)
            try:
                # Skip hidden elements
                if not el.is_visible():
                    continue
                text = ""
                try:
                    text = el.inner_text().strip()
                except:
                    pass

                label_text = ""
                try:
                    element_id = el.get_attribute("id")
                    if element_id:
                        label = self.page.locator(f"label[for='{element_id}']").first
                        if label.count() > 0:
                            label_text = label.inner_text().strip()
                except:
                    pass

                elements.append({
                    "tag": el.evaluate("e => e.tagName.toLowerCase()"),
                    "text": text,
                    "label": label_text,
                    "placeholder": el.get_attribute("placeholder"),
                    "type": el.get_attribute("type"),
                    "ariaLabel": el.get_attribute("aria-label"),
                    "id": el.get_attribute("id"),
                    "name": el.get_attribute("name"),
                    "class": el.get_attribute("class")
                })
            except:
                continue

        return elements

    def get_text_elements(self):
        selector = """
            p,
            span,
            label,
            h1,
            h2,
            h3,
            h4,
            h5,
            h6,
            li,
            td,
            th,
            a,
            div,
            button
        """

        return self.page.locator(selector).evaluate_all("""
            elements => {

                return elements
                    .filter(el => {

                        const style = window.getComputedStyle(el)

                        return (
                            style.display !== 'none' &&
                            style.visibility !== 'hidden'
                        )
                    })
                    .map(el => ({
                        tag: el.tagName.toLowerCase(),
                        text: (el.textContent || '').trim().replace("\xa0", " "),
                        id: el.id || '',
                        class: (el.className || '').toString()
                    }))
                    .filter(el => el.text)
            }
        """)
        
    def get_dropdown_options(self):
        selector = """
            [role="option"],
            [role="menuitem"],
            li,
            option,
            .MuiAutocomplete-option,
            .MuiMenuItem-root
        """

        return self.page.locator(selector).evaluate_all(r"""
            elements => {

                function normalizeText(text) {
                    return (text || '')
                        .replace(/\u00A0/g, ' ')
                        .replace(/\s+/g, ' ')
                        .trim();
                }

                function isVisible(el) {

                    const tag = el.tagName.toLowerCase();

                    // Native HTML option elements:
                    // Check visibility of the parent select.
                    if (tag === 'option') {

                        const select = el.closest('select');

                        if (!select) {
                            return false;
                        }

                        const style = window.getComputedStyle(select);
                        const rect = select.getBoundingClientRect();

                        return (
                            style.display !== 'none' &&
                            style.visibility !== 'hidden' &&
                            style.opacity !== '0' &&
                            rect.width > 0 &&
                            rect.height > 0 &&
                            !select.disabled &&
                            !el.disabled
                        );
                    }

                    // Custom dropdown options
                    const style = window.getComputedStyle(el);
                    const rect = el.getBoundingClientRect();

                    return (
                        style.display !== 'none' &&
                        style.visibility !== 'hidden' &&
                        style.opacity !== '0' &&
                        rect.width > 0 &&
                        rect.height > 0
                    );
                }

                function checkTopMost(el) {

                    const tag = el.tagName.toLowerCase();

                    // Native options are rendered by the browser.
                    // Use the parent select for hit-testing.
                    const targetElement =
                        tag === 'option'
                            ? el.closest('select')
                            : el;

                    if (!targetElement) {
                        return false;
                    }

                    const rect = targetElement.getBoundingClientRect();

                    if (rect.width <= 0 || rect.height <= 0) {
                        return false;
                    }

                    const centerX = rect.left + rect.width / 2;
                    const centerY = rect.top + rect.height / 2;

                    // Outside the viewport cannot be topmost.
                    if (
                        centerX < 0 ||
                        centerY < 0 ||
                        centerX >= window.innerWidth ||
                        centerY >= window.innerHeight
                    ) {
                        return false;
                    }

                    const topElement = document.elementFromPoint(
                        centerX,
                        centerY
                    );

                    if (!topElement) {
                        return false;
                    }

                    return (
                        topElement === targetElement ||
                        targetElement.contains(topElement)
                    );
                }

                return elements
                    .filter(el => isVisible(el))
                    .map(el => {

                        const tag = el.tagName.toLowerCase();

                        const text = normalizeText(
                            el.innerText || el.textContent
                        );

                        const directText = normalizeText(
                            el.textContent
                        );

                        const isTopMost = checkTopMost(el);

                        const className =
                            typeof el.className === 'string'
                                ? el.className
                                : '';
                        
                        return {
                            "text": text,

                            "directText": directText,

                            "ariaLabel":
                                el.getAttribute("aria-label") || '',

                            "role":
                                el.getAttribute("role") || '',

                            "tag": tag,

                            "id": el.id || '',

                            "value": el.value || '',

                            "class": className,

                            "isTopMost": isTopMost,

                            "isNativeOption":el.tagName.toLowerCase() === 'option' && el.closest('select') !== null,

                            "isActiveDropdownOption":
                                (() => {
                                    const tag = el.tagName.toLowerCase();
                                    if (tag === 'option') {
                                        const select = el.closest('select');
                                        if (!select) {
                                            return false;
                                        }
                                        const rect = select.getBoundingClientRect();
                                        const x = rect.left + rect.width / 2;
                                        const y = rect.top + rect.height / 2;
                                        const top = document.elementFromPoint(x, y);
                                        return (
                                            top === select ||
                                            select.contains(top)
                                        );
                                    }
                                    return isTopMost;
                                })()
                        };
                    });
            }
        """)

    def locate_table_action(
        self,
        table_name,
        expected_values,
        action_name
    ):
        """
        Locate an action inside a specific row of a specific table.

        Flow:

            1. Find the matching visible table using the same table-name
               resolution strategy as get_tables().
            2. Find the matching row using the table headers and expected values.
            3. Find the requested action inside the matched row.
            4. Return the Playwright Locator for the action.

        This method returns a Playwright Locator.
        It does not click the action.
        """

        tables = self.page.locator("table")
        table_count = tables.count()

        def normalize(value):
            return " ".join(
                str(value or "")
                .replace("\\u00a0", " ")
                .lower()
                .replace("-", " ")
                .split()
            )

        def table_name_matches(actual_name, expected_name):
            actual = normalize(actual_name)
            expected = normalize(expected_name)

            if not actual or not expected:
                return False

            return (
                actual == expected
                or expected in actual
                or actual in expected
            )

        for table_index in range(table_count):

            table = tables.nth(table_index)

            if not table.is_visible():
                continue

            actual_table_name = table.evaluate(
                """
                table => {

                    function normalizeText(value) {
                        return (value || '')
                            .replace(/\\u00A0/g, ' ')
                            .replace(/\\s+/g, ' ')
                            .trim();
                    }

                    // 1. aria-label
                    const ariaLabel = normalizeText(
                        table.getAttribute('aria-label')
                    );

                    if (ariaLabel) {
                        return ariaLabel;
                    }

                    // 2. aria-labelledby
                    const ariaLabelledBy =
                        table.getAttribute('aria-labelledby');

                    if (ariaLabelledBy) {
                        const labelledElement =
                            document.getElementById(ariaLabelledBy);

                        const labelledText = normalizeText(
                            labelledElement?.innerText
                        );

                        if (labelledText) {
                            return labelledText;
                        }
                    }

                    // 3. caption
                    const caption = table.querySelector('caption');
                    const captionText = normalizeText(
                        caption?.innerText
                    );

                    if (captionText) {
                        return captionText;
                    }

                    // 4. Search ancestor containers for headings
                    let currentElement = table.parentElement;
                    let depth = 0;
                    const maxDepth = 8;

                    while (
                        currentElement &&
                        depth < maxDepth
                    ) {

                        const heading =
                            currentElement.querySelector(
                                'h1, h2, h3, h4, h5, h6, [role="heading"]'
                            );

                        const headingText = normalizeText(
                            heading?.innerText
                        );

                        if (headingText) {
                            return headingText;
                        }

                        const precedingHeader =
                            currentElement.querySelector(
                                ':scope > header'
                            );

                        if (precedingHeader) {
                            const headerText = normalizeText(
                                precedingHeader.innerText
                            );

                            if (headerText) {
                                return headerText;
                            }
                        }

                        let previousSibling =
                            currentElement.previousElementSibling;

                        while (previousSibling) {

                            if (
                                previousSibling.tagName.toLowerCase() ===
                                'header'
                            ) {
                                const headerText = normalizeText(
                                    previousSibling.innerText
                                );

                                if (headerText) {
                                    return headerText;
                                }
                            }

                            previousSibling =
                                previousSibling.previousElementSibling;
                        }

                        currentElement =
                            currentElement.parentElement;

                        depth++;
                    }

                    return '';
                }
                """
            )

            print(
                f"TABLE CANDIDATE: "
                f"actual='{actual_table_name}' "
                f"expected='{table_name}'"
            )

            if not table_name_matches(
                actual_table_name,
                table_name
            ):
                continue

            print(
                f"MATCHED TABLE: "
                f"actual='{actual_table_name}'"
            )

            # --------------------------------------------------
            # Find rows in the matched table
            # --------------------------------------------------

            rows = table.locator("tbody tr")
            row_count = rows.count()

            if row_count == 0:
                rows = table.locator("tr")
                row_count = rows.count()

            for row_index in range(row_count):

                row = rows.nth(row_index)

                if not row.is_visible():
                    continue

                row_matches = row.evaluate(
                    """
                    (row, expectedValues) => {

                        function normalize(value) {
                            return (value || '')
                                .replace(/\\u00A0/g, ' ')
                                .replace(/\\s+/g, ' ')
                                .trim()
                                .toLowerCase();
                        }

                        function normalizeColumn(value) {
                            return normalize(value)
                                .replace(/[^a-z0-9]/g, '');
                        }

                        function cellMatchesExpected(cell, expectedValue) {
                            const expected = normalize(expectedValue);
                            if (!expected || !cell) {
                                return false;
                            }

                            // ============================================
                            // 1. Exact match against complete cell text
                            // ============================================
                            if (normalize(cell.innerText) === expected) {
                                return true;
                            }

                            // ============================================
                            // 2. Match primary text inside the cell
                            // ============================================
                            const primary = cell.querySelector(
                                ':scope > div, :scope > span, :scope > a, :scope > p'
                            );

                            if (primary) {
                                const primaryText = normalize(
                                    primary.innerText
                                );
                                if (primaryText === expected) {
                                    return true;
                                }

                                // Check direct child elements
                                for (const child of primary.children) {
                                    if (
                                        normalize(child.innerText) === expected
                                    ) {
                                        return true;
                                    }
                                }
                            }

                            // ============================================
                            // 3. Match first displayed line
                            // ============================================
                            const firstLine = (cell.innerText || '')
                                .split(/\\r?\\n/)
                                .map(line => normalize(line))
                                .find(Boolean);

                            if (firstLine === expected) {
                                return true;
                            }

                            return false;
                        }

                        const table = row.closest('table');

                        if (!table) {
                            return false;
                        }

                        const headerElements = Array.from(
                            table.querySelectorAll(
                                'thead th, thead td'
                            )
                        );

                        let headers = headerElements.map(
                            header => normalize(header.innerText)
                        );

                        if (!headers.length) {
                            const firstRow = table.querySelector('tr');

                            if (!firstRow) {
                                return false;
                            }

                            headers = Array.from(
                                firstRow.querySelectorAll('th, td')
                            ).map(
                                header => normalize(header.innerText)
                            );
                        }

                        const cells = Array.from(
                            row.querySelectorAll(
                                ':scope > th, :scope > td'
                            )
                        );

                        const cellValues = cells.map(
                            cell => normalize(cell.innerText)
                        );

                        for (
                            const [
                                expectedColumn,
                                expectedValue
                            ] of Object.entries(expectedValues || {})
                        ) {

                            const normalizedExpectedColumn =
                                normalize(expectedColumn);

                            const compactExpectedColumn =
                                normalizeColumn(expectedColumn);

                            let columnIndex = headers.findIndex(
                                header =>
                                    header ===
                                    normalizedExpectedColumn
                            );

                            if (columnIndex === -1) {
                                columnIndex = headers.findIndex(
                                    header =>
                                        normalizeColumn(header) ===
                                        compactExpectedColumn
                                );
                            }

                            if (columnIndex === -1) {
                                columnIndex = headers.findIndex(
                                    header =>
                                        header.includes(
                                            normalizedExpectedColumn
                                        ) ||
                                        normalizedExpectedColumn.includes(
                                            header
                                        )
                                );
                            }

                            if (columnIndex === -1) {
                                return false;
                            }

                            if (
                                !cellMatchesExpected(
                                    cells[columnIndex],
                                    expectedValue
                                )
                            ) {
                                return false;
                            }
                        }

                        return true;
                    }
                    """,
                    expected_values
                )

                if not row_matches:
                    continue

                print(
                    f"MATCHED ROW: "
                    f"index={row_index} "
                    f"values={expected_values}"
                )

                # --------------------------------------------------
                # Find action inside the matched row
                # --------------------------------------------------

                action_locator = row.locator(
                    "button, a, [role='button']"
                )

                action_count = action_locator.count()

                for action_index in range(action_count):

                    action = action_locator.nth(action_index)

                    if not action.is_visible():
                        continue

                    action_matches = action.evaluate(
                        """
                        (element, expectedAction) => {

                            function normalize(value) {
                                return (value || '')
                                    .replace(/\\u00A0/g, ' ')
                                    .replace(/[^a-z0-9\\s]/gi, ' ')
                                    .replace(/\\s+/g, ' ')
                                    .trim()
                                    .toLowerCase();
                            }

                            const expected = normalize(
                                expectedAction
                            );

                            const actual =
                                normalize(
                                    element.getAttribute('title')
                                ) ||
                                normalize(
                                    element.getAttribute('aria-label')
                                ) ||
                                normalize(
                                    element.innerText
                                ) ||
                                normalize(
                                    element.textContent
                                );

                            return (
                                actual === expected ||
                                actual.includes(expected) ||
                                expected.includes(actual)
                            );
                        }
                        """,
                        action_name
                    )

                    if action_matches:

                        print(
                            f"MATCHED ACTION: "
                            f"'{action_name}'"
                        )

                        return action

        print(
            f"TABLE ACTION NOT FOUND: "
            f"table='{table_name}', "
            f"row={expected_values}, "
            f"action='{action_name}'"
        )

        return None

    def get_file_input_elements(self):
        """
        Collect all native HTML file inputs, including hidden inputs.

        Returns metadata used by upload-specific element resolution.

        Existing clickable/input observation methods remain unchanged.
        """

        selector = 'input[type="file"]'

        return self.page.locator(selector).evaluate_all(
            r"""
            elements => {
                const normalize = value =>
                    (value || "")
                        .replace(/\s+/g, " ")
                        .trim();
                const getText = element => {
                    if (!element) {
                        return "";
                    }
                    return normalize(
                        element.innerText ||
                        element.textContent ||
                        ""
                    );
                };

                const getUploadFieldInfo = element => {
                    const field = element.closest(
                        ".flex.flex-col.gap-1, " +
                        '[class*="upload-field"], ' +
                        '[class*="file-upload"]'
                    );
                    if (!field) {
                        return {
                            fieldTitle: "",
                            fieldText: ""
                        };
                    }

                    const title = field.querySelector(
                        "span, label, h1, h2, h3, h4, h5, h6"
                    );

                    return {
                        fieldTitle: getText(title),
                        fieldText: getText(field)
                    };
                };

                const getLabelText = element => {
                    const labels = [];
                    // Labels associated using for="inputId"
                    if (element.labels) {
                        for (const label of element.labels) {
                            const text = getText(label);
                            if (text) {
                                labels.push(text);
                            }
                        }
                    }

                    // Input wrapped inside a label
                    const parentLabel = element.closest("label");
                    if (parentLabel) {
                        const text = getText(parentLabel);
                        if (text) {
                            labels.push(text);
                        }
                    }

                    // aria-labelledby
                    const labelledBy =
                        element.getAttribute("aria-labelledby");
                    if (labelledBy) {
                        for (const id of labelledBy.split(/\s+/)) {
                            const label =
                                document.getElementById(id);
                            const text = getText(label);
                            if (text) {
                                labels.push(text);
                            }
                        }
                    }
                    return [...new Set(labels)].join(" ");
                };

                const getHierarchy = element => {
                    const hierarchy = [];
                    let parent = element.parentElement;
                    for (
                        let depth = 0;
                        parent && depth < 5;
                        depth++, parent = parent.parentElement
                    ) {
                        hierarchy.push({
                            tag: parent.tagName.toLowerCase(),
                            id: parent.id || "",
                            class: (
                                parent.className || ""
                            ).toString(),
                            role: parent.getAttribute("role") || "",
                            ariaLabel:
                                parent.getAttribute("aria-label") || "",
                            text: getText(parent).slice(0, 300)
                        });
                    }
                    return hierarchy;
                };

                const getModalInfo = element => {
                    const modal = element.closest(
                        '[role="dialog"], dialog, ' +
                        '[aria-modal="true"], ' +
                        '.modal, .drawer, ' +
                        '[class*="modal"], [class*="drawer"]'
                    );

                    if (!modal) {
                        return {
                            inModal: false,
                            modalTitle: ""
                        };
                    }

                    const heading = modal.querySelector(
                        'h1, h2, h3, h4, h5, h6, ' +
                        '[role="heading"]'
                    );

                    return {
                        inModal: true,
                        modalTitle: getText(heading)
                    };
                };

                const getContainerInfo = element => {
                    const container = element.closest(
                        'section, article, form, fieldset, ' +
                        '[role="group"], ' +
                        '[class*="card"], [class*="Card"], ' +
                        '[class*="upload"], [class*="Upload"]'
                    );

                    if (!container) {
                        return {
                            containerId: "",
                            cardTitle: "",
                            cardText: ""
                        };
                    }

                    const heading = container.querySelector(
                        'h1, h2, h3, h4, h5, h6, ' +
                        '[role="heading"], legend'
                    );

                    return {
                        containerId: container.id || "",
                        cardTitle: getText(heading),
                        cardText: getText(container).slice(0, 1000)
                    };
                };

                const getNearbyControls = element => {
                    const parent =
                        element.parentElement;

                    if (!parent) {
                        return [];
                    }

                    const controls = parent.querySelectorAll(
                        'button, label, [role="button"]'
                    );

                    return [...controls].map(control => ({
                        tag: control.tagName.toLowerCase(),
                        text: getText(control),
                        ariaLabel:
                            control.getAttribute("aria-label") || "",
                        htmlFor:
                            control.getAttribute("for") || ""
                    }));
                };

                return elements.map((element, index) => {
                    const modalInfo =
                        getModalInfo(element);
                    const containerInfo =
                        getContainerInfo(element);
                    const rect =element.getBoundingClientRect();
                    const style =window.getComputedStyle(element);
                    const uploadFieldInfo = getUploadFieldInfo(element);

                    return {
                        // ---------------------------------
                        // Identity
                        // ---------------------------------
                        index: index,
                        tag: "input",
                        type: "file",
                        id: element.id || "",
                        name: element.name || "",
                        testId:element.getAttribute("data-testid") || "",
                        fieldTitle: uploadFieldInfo.fieldTitle,
                        fieldText: uploadFieldInfo.fieldText,
                        class: (
                            element.className || ""
                        ).toString(),

                        // ---------------------------------
                        // Accessibility
                        // ---------------------------------
                        labelText:
                            getLabelText(element),
                        ariaLabel:
                            element.getAttribute("aria-label") || "",
                        ariaLabelledBy:
                            element.getAttribute("aria-labelledby") || "",
                        title:
                            element.getAttribute("title") || "",

                        // ---------------------------------
                        // File Attributes
                        // ---------------------------------
                        accept:
                            element.getAttribute("accept") || "",
                        multiple:
                            element.multiple,
                        disabled:
                            element.disabled,
                        required:
                            element.required,

                        // ---------------------------------
                        // Visibility Metadata
                        // Informational only
                        // ---------------------------------
                        visible:
                            style.display !== "none" &&
                            style.visibility !== "hidden" &&
                            rect.width > 0 &&
                            rect.height > 0,
                        inViewport:
                            rect.top >= 0 &&
                            rect.left >= 0 &&
                            rect.bottom <= window.innerHeight &&
                            rect.right <= window.innerWidth,

                        // ---------------------------------
                        // Context
                        // ---------------------------------
                        inModal:
                            modalInfo.inModal,
                        modalTitle:
                            modalInfo.modalTitle,
                        containerId:
                            containerInfo.containerId,
                        cardTitle:
                            containerInfo.cardTitle,
                        cardText:
                            containerInfo.cardText,
                        hierarchy:
                            getHierarchy(element),
                        nearbyControls:
                            getNearbyControls(element)
                    };
                });
            }
            """
        )
