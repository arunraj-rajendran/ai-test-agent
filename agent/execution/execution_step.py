from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ExecutionStep:
    action: str
    target: str = ""
    value: str | list[str] = ""
    context: str = ""
    optional: bool = False
    timeout: int = 30
    selector: Optional[str] = None
    blur: bool = False

    #------------ Element Verification ------------
    element_type: str = ""
    
    #------------ Table Actions ------------
    table: str = ""
    action_name: str = ""
    match: dict = field(default_factory=dict)

    # ------------ File Upload Actions ------------
    multiple: bool = False
    upload_method: str = "input"
    replace: bool = False

    @property

    def display_target(self):
        if self.action == "click_table_action":
            return self.action_name

        return self.target or self.value

    @property
    def step_name(self):
        if self.action == "verify_table_row":
            return (f"{self.action} - "f"{self.table}")

        if self.action == "click_table_action":
            return f"{self.action} - {self.action_name}"

        return (f"{self.action} - {self.display_target}")