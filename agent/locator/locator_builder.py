import re

class LocatorBuilder:

    def __init__(self, page):
        self.page = page

    def build_locator_from_ai_candidate(self,candidate):

        strategy = candidate.get(
            "strategy",
            ""
        ).lower()

        try:

            if strategy == "css":
                return self.page.locator(
                    candidate["value"]
                )

            elif strategy == "xpath":

                return self.page.locator(
                    candidate["value"]
                )

            elif strategy == "text":
                try:
                    return self.page.get_by_text(
                        candidate["text"]
                    )
                except:
                    return self.page.get_by_text(
                        candidate["value"])

            elif strategy == "placeholder":

                return self.page.get_by_placeholder(
                    candidate["value"]
                )

            elif strategy == "label":

                return self.page.get_by_label(
                    candidate["value"]
                )

            elif strategy == "alt":

                return self.page.get_by_alt_text(
                    candidate["value"]
                )

            elif strategy == "role":

                return self.page.get_by_role(
                    candidate["role"],
                    name=candidate.get(
                        "name"
                    )
                )
            
            elif strategy == "class":

                return self.page.locator(
                    candidate["value"]
                )

            elif strategy == "id":

                return self.page.locator(
                    f"#{candidate['value']}"
                )

            elif strategy == "name":
                return self.page.locator(
                    f'[name="{candidate["value"]}"]'
                )

        except Exception as ex:

            print(
                f"Invalid AI locator: {ex}"
            )

        return None 

    def normalize(self, text):
        if not text:
            return ""
        text = text.lower()
        # remove special chars
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        # remove extra spaces
        text = " ".join(text.split())
        return text