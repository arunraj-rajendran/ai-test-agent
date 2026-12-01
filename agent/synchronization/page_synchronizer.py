import time


class PageSynchronizer:

    def __init__(self, page):
        self.page = page
        self.before_url = ""

    def set_page(self, page):
        """
        Called whenever Executor switches to a different Playwright page.
        """
        self.page = page

    def wait_for_page_ready(self, timeout=25000):
        print("Waiting for page ready")
        try:
            self.page.wait_for_load_state(
                "domcontentloaded",
                timeout=timeout
            )
            try:
                self.page.wait_for_load_state(
                    "networkidle",
                    timeout=timeout
                )
            except:
                pass

            self.page.wait_for_timeout(1000)

            after_url = self.page.url
            if self.before_url != after_url:
                self.page.wait_for_function("""
                () => {
                    const images = [...document.images];
                    if (images.length === 0)
                        return true;
                    const pending = images.filter(
                        img => !img.complete
                    ).length;
                    return pending <= 1;
                }
                """, timeout=10000)

                self.page.wait_for_function("""
                () => {
                    const images = [...document.querySelectorAll(
                        '.lazy-load-image-background'
                    )];

                    const visible = images.filter(
                        img => img.offsetWidth > 0 && img.offsetHeight > 0
                    );

                    if (visible.length === 0)
                        return false;

                    const loaded = visible.filter(
                        img => img.classList.contains('lazy-load-image-loaded')
                    );

                    return loaded.length / visible.length > 0.9;
                }
                """, timeout=15000)

                self.before_url = after_url
                self.page.wait_for_timeout(500)

        except Exception as e:

            print(f"Page synchronization warning: {e}")

    def wait_for_transient_toast(self, timeout=1500):
        """
        Wait briefly for a transient toast/snackbar to appear.

        Returns True as soon as a visible toast is found.
        Returns False if no visible toast appears within the timeout.
        """
        try:
            self.page.wait_for_function( 
                """
                () => {
                    const selectors = [
                        '[role="alert"]',
                        '.Toastify__toast',
                        '.toast',
                        '.MuiSnackbar-root',
                        '.ant-notification-notice',
                        '.ant-message-notice',
                        '.p-toast-message'
                    ];

                    return selectors.some(selector => {
                        return [...document.querySelectorAll(selector)].some(el => {
                            const style = window.getComputedStyle(el);
                            const rect = el.getBoundingClientRect();

                            return (
                                style.display !== 'none' &&
                                style.visibility !== 'hidden' &&
                                parseFloat(style.opacity || '1') > 0 &&
                                rect.width > 0 &&
                                rect.height > 0
                            );
                        });
                    });
                }
                """,
                timeout=timeout
            )
            return True

        except Exception:
            return False


    def wait_for_dom_stable(self, timeout=25000):
        after_url = self.page.url
        """if self.before_url != after_url:
            self.page.wait_for_timeout(7000)
        else:
            self.page.wait_for_timeout(500)"""
        waitingPageLoad = time.time()
        try:
            self.page.wait_for_load_state(
                "domcontentloaded",
                timeout=timeout
            )
            try:
                self.page.wait_for_load_state(
                    "networkidle",
                    timeout=timeout
                )
            except:
                pass
            previous = None
            stable_count = 0

            for _ in range(25):
                current = self.page.evaluate("""
                () => ({
                    textLength: document.body.innerText.length,
                    nodeCount: document.querySelectorAll('*').length
                })
                """)

                if current == previous:
                    stable_count += 1
                    if stable_count >= 3:
                        duration_ms = round((time.time() - waitingPageLoad) * 1000)
                        print(f"⏱️ Page load wait completed in {duration_ms} ms")
                        self.before_url = after_url
                        return True
                else:
                    stable_count = 0
                previous = current
                self.page.wait_for_timeout(500)

            duration_ms = round((time.time() - waitingPageLoad) * 1000)
            print(f"⏱️ Page load wait completed in {duration_ms} ms")
            self.before_url = after_url
            return False   

        except:
            duration_ms = round((time.time() - waitingPageLoad) * 1000)
            print(f"⏱️ Page load wait completed in {duration_ms} ms")
            self.before_url = after_url
            pass

    def wait_for_page_loaded(self, timeout=25000):
        after_url = self.page.url
        """if self.before_url != after_url:
            self.page.wait_for_timeout(7000)
        else:
            self.page.wait_for_timeout(500)"""
        waitingPageLoad = time.time()
        try:
            self.page.wait_for_load_state(
                "domcontentloaded",
                timeout=timeout
            )
            try:
                self.page.wait_for_load_state(
                    "networkidle",
                    timeout=timeout
                )
            except:
                pass
            try:
                self.page.wait_for_function(
                    """
                    () => {
                        const loaders =
                            document.querySelectorAll(
                                '[role="progressbar"],\
                                .loading,\
                                .loader,\
                                .spinner
                            );
                        return loaders.length === 0;
                    }
                    """,
                    timeout=timeout
                )
            except:
                pass

            try:
                self.page.wait_for_function("""
                    () => {
                        const spinners = [...document.querySelectorAll('[role="progressbar"]')]
                            .filter(el => el.getAttribute('aria-valuenow') === null);
                        return spinners.length === 0;
                    }
                    """, timeout=10000)
            except:
                pass

            previous = None
            stable_count = 0

            for _ in range(25):
                current = self.page.evaluate("""
                () => ({
                    textLength: document.body.innerText.length,
                    nodeCount: document.querySelectorAll('*').length
                })
                """)

                if current == previous:
                    stable_count += 1
                    if stable_count >= 3:
                        duration_ms = round((time.time() - waitingPageLoad) * 1000)
                        print(f"⏱️ Page load wait completed in {duration_ms} ms")
                        self.before_url = after_url
                        return True
                else:
                    stable_count = 0
                previous = current
                self.page.wait_for_timeout(500)

            duration_ms = round((time.time() - waitingPageLoad) * 1000)
            print(f"⏱️ Page load wait completed in {duration_ms} ms")
            self.before_url = after_url
            return False   

        except:
            duration_ms = round((time.time() - waitingPageLoad) * 1000)
            print(f"⏱️ Page load wait completed in {duration_ms} ms")
            self.before_url = after_url
            pass