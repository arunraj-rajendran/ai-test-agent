from playwright.async_api import Locator
from dataclasses import dataclass

@dataclass
class ElementMatch:
    locator: Locator
    selector: str