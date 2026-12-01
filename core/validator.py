class Validator:

    def __init__(self, page):
        self.page = page

    def verify_text(self, text):

        content = self.page.locator("body").inner_text()

        return text.lower() in content.lower()

    def verify_url(self, expected):

        return expected.lower() in self.page.url.lower()

    def verify_title(self, expected):

        return expected.lower() in self.page.title().lower()