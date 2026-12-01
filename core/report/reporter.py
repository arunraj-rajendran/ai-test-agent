import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4


class Reporter:
    """Collect execution results and persist a per-run JSON report."""

    def __init__(self, reports_dir="reports"):
        self.reports_dir = Path(reports_dir)
        self.started_at = datetime.now()
        self.execution_id = (
            self.started_at.strftime("%Y%m%d_%H%M%S_%f")
            + "_" + uuid4().hex[:8]
        )
        self.execution_dir = self.reports_dir / "executions" / self.execution_id
        self.report = {
            "execution_id": self.execution_id,
            "execution_start": self.started_at.isoformat(),
            "steps": [],
        }

    def add_step(
        self,
        step_name,
        status,
        healed=False,
        action=None,
        target=None,
        actual=None,
        expected=None,
        table_name=None,
        match=None,
        screenshot=None,
        error=None,
        duration_ms=None,
        execution_state=None,
    ):
        self.report["steps"].append({
            "step": step_name,
            "status": status,
            "healed": healed,
            "action": action,
            "target": target,
            "expected": expected,
            "actual": actual,
            "table_name": table_name,
            "match": match,
            "screenshot": screenshot,
            "error": error,
            "duration_ms": duration_ms,
            "execution_state": execution_state,
            "timestamp": datetime.now().isoformat(),
        })

    def update_last_step(
        self,
        execution_state=None,
        decision=None,
        transient_events=None,
    ):
        if not self.report["steps"]:
            return
        last_step = self.report["steps"][-1]
        if execution_state is not None:
            last_step["execution_state"] = execution_state
        if decision is not None:
            last_step["decision"] = decision
        if transient_events is not None:
            last_step["transient_events"] = transient_events

    def save(self):
        """Save this run; preserve the existing save() return contract."""
        ended_at = datetime.now()
        self.report["execution_end"] = ended_at.isoformat()
        self.report["duration_ms"] = round(
            (ended_at - self.started_at).total_seconds() * 1000
        )

        steps = self.report["steps"]
        passed = sum(str(s.get("status", "")).upper() == "PASSED" for s in steps)
        failed = sum(str(s.get("status", "")).upper() == "FAILED" for s in steps)
        skipped = sum(str(s.get("status", "")).upper() == "SKIPPED" for s in steps)
        self.report["summary"] = {
            "total": len(steps),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "other": len(steps) - passed - failed - skipped,
            "pass_rate": round(passed / len(steps) * 100, 2) if steps else 0.0,
        }

        self.execution_dir.mkdir(parents=True, exist_ok=True)
        report_path = self.execution_dir / "report.json"
        with report_path.open("w", encoding="utf-8") as f:
            json.dump(self.report, f, indent=4, ensure_ascii=False)

        self._update_history(report_path)
        print(f"\nReport saved: {report_path}")
        return str(report_path)

    def _update_history(self, report_path):
        """Maintain metadata for the consolidated dashboard (Stage 4)."""
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        history_path = self.reports_dir / "history.json"
        history = []
        if history_path.exists():
            with history_path.open("r", encoding="utf-8") as f:
                history = json.load(f)
            if not isinstance(history, list):
                raise ValueError(f"Expected a list in {history_path}")

        entry = {
            "execution_id": self.execution_id,
            "execution_start": self.report["execution_start"],
            "execution_end": self.report["execution_end"],
            "duration_ms": self.report["duration_ms"],
            "summary": self.report["summary"],
            "status": "FAILED" if self.report["summary"]["failed"] else (
                "PASSED" if self.report["summary"]["total"] and
                self.report["summary"]["other"] == 0 and
                self.report["summary"]["skipped"] == 0 else "INCOMPLETE"
            ),
            "json_report": report_path.relative_to(self.reports_dir).as_posix(),
            "html_report": (self.execution_dir / "report.html")
                .relative_to(self.reports_dir).as_posix(),
        }
        history = [item for item in history if item.get("execution_id") != self.execution_id]
        history.insert(0, entry)
        temporary = history_path.with_name(history_path.name + ".tmp")
        with temporary.open("w", encoding="utf-8") as f:
            json.dump(history, f, indent=4, ensure_ascii=False)
        temporary.replace(history_path)
