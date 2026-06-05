from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from .models import RunReport, SaveWorkflowRequest, Workflow


class JsonStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({"workflows": {}, "runs": {}})

    def save_workflow(self, payload: SaveWorkflowRequest) -> Workflow:
        workflow_data = {
            "name": payload.name,
            "nodes": payload.nodes,
            "edges": payload.edges,
            "updated_at": datetime.now(UTC),
        }
        if payload.id:
            workflow_data["id"] = payload.id
        workflow = Workflow(**workflow_data)

        data = self._read()
        data["workflows"][workflow.id] = workflow.model_dump(mode="json")
        self._write(data)
        return workflow

    def get_workflow(self, workflow_id: str) -> Workflow | None:
        raw = self._read()["workflows"].get(workflow_id)
        return Workflow.model_validate(raw) if raw else None

    def list_workflows(self) -> list[Workflow]:
        workflows = [
            Workflow.model_validate(raw)
            for raw in self._read()["workflows"].values()
        ]
        return sorted(workflows, key=_workflow_sort_key, reverse=True)

    def save_run(self, report: RunReport) -> RunReport:
        data = self._read()
        data["runs"].setdefault(report.workflow_id, {})
        data["runs"][report.workflow_id][report.id] = report.model_dump(mode="json")
        self._write(data)
        return report

    def get_run(self, workflow_id: str, run_id: str) -> RunReport | None:
        raw = self._read()["runs"].get(workflow_id, {}).get(run_id)
        return RunReport.model_validate(raw) if raw else None

    def _read(self) -> dict:
        with self.path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _write(self, data: dict) -> None:
        temp_path = self.path.with_suffix(".tmp")
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        temp_path.replace(self.path)


def _workflow_sort_key(workflow: Workflow) -> datetime:
    if workflow.updated_at.tzinfo is None:
        return workflow.updated_at.replace(tzinfo=UTC)
    return workflow.updated_at.astimezone(UTC)
