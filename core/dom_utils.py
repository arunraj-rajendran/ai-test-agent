SCROLL_UTILS_JS = r"""
function isScrollable(element) {
    if (!element) {
        return false;
    }

    const style = window.getComputedStyle(element);

    const overflowY = style.overflowY;
    const overflowX = style.overflowX;

    const canScrollY =
        ['auto', 'scroll', 'overlay'].includes(overflowY) &&
        element.scrollHeight > element.clientHeight + 1;

    const canScrollX =
        ['auto', 'scroll', 'overlay'].includes(overflowX) &&
        element.scrollWidth > element.clientWidth + 1;

    return canScrollY || canScrollX;
}


function getScrollableAncestors(element) {
    const ancestors = [];

    let current = element.parentElement;

    while (current && current !== document.body) {

        if (isScrollable(current)) {
            ancestors.push(current);
        }

        current = current.parentElement;
    }

    return ancestors;
}


function isInsideRect(elementRect, containerRect) {

    return (
        elementRect.top >= containerRect.top &&
        elementRect.bottom <= containerRect.bottom &&
        elementRect.left >= containerRect.left &&
        elementRect.right <= containerRect.right
    );
}


function getRelativePosition(elementRect, containerRect) {

    if (elementRect.bottom <= containerRect.top) {
        return 'above';
    }

    if (elementRect.top >= containerRect.bottom) {
        return 'below';
    }

    if (elementRect.right <= containerRect.left) {
        return 'left';
    }

    if (elementRect.left >= containerRect.right) {
        return 'right';
    }

    return 'visible';
}


function getScrollInfo(element) {

    const rect = element.getBoundingClientRect();

    const scrollableAncestors = getScrollableAncestors(element);

    /*
     * 1. Check whether a scrollable container clips the element.
     *    Preserve the existing nearest-to-farthest behavior.
     */

    for (let index = 0; index < scrollableAncestors.length; index++) {

        const container = scrollableAncestors[index];

        const containerRect = container.getBoundingClientRect();

        const position = getRelativePosition(rect, containerRect);

        if (position !== 'visible') {

            return {
                needsScroll: true,
                position: position,
                scrollType: 'container',
                scrollDepth: index,

                scrollContainer: {
                    tag: container.tagName.toLowerCase(),
                    id: container.id || '',
                    className:
                        typeof container.className === 'string'
                            ? container.className
                            : '',
                    role: container.getAttribute('role') || '',
                    scrollTop: container.scrollTop,
                    scrollLeft: container.scrollLeft,
                    scrollHeight: container.scrollHeight,
                    clientHeight: container.clientHeight,
                    scrollWidth: container.scrollWidth,
                    clientWidth: container.clientWidth
                }
            };
        }
    }


    /*
     * 2. Check whether the element is inside the browser viewport.
     */

    const inViewport =
        rect.bottom > 0 &&
        rect.right > 0 &&
        rect.top < window.innerHeight &&
        rect.left < window.innerWidth;

    if (!inViewport) {

        let position = 'below';

        if (rect.bottom <= 0) {
            position = 'above';
        }
        else if (rect.right <= 0) {
            position = 'left';
        }
        else if (rect.left >= window.innerWidth) {
            position = 'right';
        }

        return {
            needsScroll: true,
            position: position,
            scrollType: 'page',
            scrollDepth: null,
            scrollContainer: null
        };
    }


    /*
     * 3. The element is inside the viewport.
     *    Check whether another element covers its center.
     */

    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;

    const topElement = document.elementFromPoint(centerX, centerY);

    const isTopMost =
        topElement === element ||
        (
            topElement !== null &&
            element.contains(topElement)
        );

    if (!isTopMost) {

        /*
         * 4. The element is obstructed.
         *    Prefer the nearest scrollable ancestor that can move
         *    the element vertically or horizontally.
         */

        for (let index = 0; index < scrollableAncestors.length; index++) {

            const container = scrollableAncestors[index];

            const canScrollY =
                container.scrollHeight > container.clientHeight + 1;

            const canScrollX =
                container.scrollWidth > container.clientWidth + 1;

            if (canScrollY || canScrollX) {

                return {
                    needsScroll: true,
                    position: 'obstructed',
                    scrollType: 'container',
                    scrollDepth: index,

                    scrollContainer: {
                        tag: container.tagName.toLowerCase(),
                        id: container.id || '',
                        className:
                            typeof container.className === 'string'
                                ? container.className
                                : '',
                        role: container.getAttribute('role') || '',
                        scrollTop: container.scrollTop,
                        scrollLeft: container.scrollLeft,
                        scrollHeight: container.scrollHeight,
                        clientHeight: container.clientHeight,
                        scrollWidth: container.scrollWidth,
                        clientWidth: container.clientWidth
                    }
                };
            }
        }


        /*
         * 5. No scrollable ancestor was found.
         *    Try page scrolling as a fallback.
         */

        return {
            needsScroll: true,
            position: 'obstructed',
            scrollType: 'page',
            scrollDepth: null,
            scrollContainer: null
        };
    }


    /*
     * 6. The element is visible and not obstructed.
     */

    return {
        needsScroll: false,
        position: 'visible',
        scrollType: null,
        scrollDepth: null,
        scrollContainer: null
    };
}
"""