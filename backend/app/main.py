from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .engine import WorkflowEngine
from .models import RunReport, SaveWorkflowRequest, Workflow
from .store import JsonStore


app = FastAPI(title="FlowForge API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = JsonStore(Path(__file__).resolve().parents[1] / "data" / "flowforge.json")
engine = WorkflowEngine()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/workflows", response_model=Workflow)
def save_workflow(payload: SaveWorkflowRequest) -> Workflow:
    return store.save_workflow(payload)


@app.get("/api/workflows", response_model=list[Workflow])
def list_workflows() -> list[Workflow]:
    return store.list_workflows()


@app.get("/api/workflows/", response_model=list[Workflow], include_in_schema=False)
def list_workflows_slash() -> list[Workflow]:
    return store.list_workflows()


@app.get("/api/workflows/{workflow_id}", response_model=Workflow)
def get_workflow(workflow_id: str) -> Workflow:
    workflow = store.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow


@app.post("/api/workflows/{workflow_id}/run", response_model=RunReport)
def run_workflow(workflow_id: str) -> RunReport:
    workflow = store.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    report = engine.run(workflow)
    return store.save_run(report)


@app.get("/api/workflows/{workflow_id}/runs/{run_id}", response_model=RunReport)
def get_run(workflow_id: str, run_id: str) -> RunReport:
    report = store.get_run(workflow_id, run_id)
    if not report:
        raise HTTPException(status_code=404, detail="Run not found")
    return report
