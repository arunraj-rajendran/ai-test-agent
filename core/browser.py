from pathlib import Path
from playwright.sync_api import sync_playwright

AUTH_FILE = Path("auth/auth_state.json")

class BrowserManager:

    def __init__(self):

        self.playwright = None
        self.browser = None
        self.page = None

    def start(self):

        self.playwright = sync_playwright().start()

        self.browser = self.playwright.chromium.launch(
            headless=False,
            args=["--start-maximized"]
        )

        if AUTH_FILE.exists():
            print("Loading saved authentication state...")
            self.context = self.browser.new_context(storage_state=str(AUTH_FILE),no_viewport=True)
        else:
            print("No authentication state found.")
            self.context = self.browser.new_context(no_viewport=True)

        #self.context = self.browser.new_context(no_viewport=True)
        self.page = self.context.new_page()

        return self.page

    def stop(self):
        
        if self.context:
            self.context.close()

        if self.browser:
            self.browser.close()

        if self.playwright:
            self.playwright.stop()