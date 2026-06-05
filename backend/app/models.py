from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


NodeKind = Literal["trigger", "code"]
NodeStatus = Literal["success", "error", "skipped"]


class Position(BaseModel):
    x: float = 0
    y: float = 0


class WorkflowNode(BaseModel):
    id: str
    type: NodeKind
    label: str
    position: Position = Field(default_factory=Position)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=lambda: ["data"])
    code: str = ""
    trigger_payload: Any = Field(default_factory=dict)


class WorkflowEdge(BaseModel):
    id: str
    source: str
    target: str
    source_output: str
    target_input: str


class Workflow(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = "Untitled workflow"
    nodes: list[WorkflowNode] = Field(default_factory=list)
    edges: list[WorkflowEdge] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SaveWorkflowRequest(BaseModel):
    id: str | None = None
    name: str = "Untitled workflow"
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]


class NodeRunResult(BaseModel):
    node_id: str
    status: NodeStatus
    outputs: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    stderr: str | None = None
    duration_ms: float = 0


class RunReport(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    workflow_id: str
    status: Literal["success", "error"] = "success"
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    node_results: dict[str, NodeRunResult] = Field(default_factory=dict)
