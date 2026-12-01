"""Per-execution screenshot storage for AI Testing Agent.

Screenshots are stored beside the execution report, so relative paths in
report.json and report.html remain valid when an execution folder is moved.
"""
from datetime import datetime
from pathlib import Path
from uuid import uuid4
import re


class ScreenshotManager:
    def __init__(self, execution_dir=None):
        # Legacy behavior remains available to callers not yet passing a run folder.
        self.folder = (
            Path(execution_dir) / "screenshots"
            if execution_dir is not None
            else Path.cwd() / "reports" / "screenshots"
        ).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)

    def capture(self, page, step_name):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(step_name)).strip("._-")
        safe_name = (safe_name or "step")[:90]
        filename = self.folder / f"{timestamp}_{safe_name}_{uuid4().hex[:8]}.png"
        page.screenshot(
            path=str(filename),
            full_page=False,
            animations="disabled",
        )
        # The HTML reporter resolves relative paths from report.json's folder.
        # Returning a relative path avoids machine-specific absolute references.
        if self.folder.name == "screenshots" and self.folder.parent.name != "reports":
            return (Path("screenshots") / filename.name).as_posix()
        return str(filename)
