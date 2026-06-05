# FlowForge

FlowForge is a focused MVP of a workflow automation engine inspired by n8n and Zapier. It includes a React Flow canvas, configurable Trigger and Code nodes, persisted workflows, a FastAPI execution engine, sandboxed Python subprocess execution, conditional branching, and post-run node visualization.

## Run Locally

Backend on Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend in a second terminal:

```powershell
cd frontend
npm install
npm.cmd run dev
```

Open `http://localhost:5173`. The frontend proxies `/api` requests to `http://127.0.0.1:8000`.

If `npm` is not blocked by the Windows execution policy, `npm run dev` also works.

## Docker

If Docker is available, both services can be started with:

```bash
docker compose up
```

The backend runs on `http://127.0.0.1:8000` and the frontend runs on `http://localhost:5173`.

## What Works

- React Flow workflow canvas with dynamic named input and output handles.
- Trigger Node with configurable static JSON payload.
- Code Node with configurable Python code, inputs, and outputs.
- Node and edge creation/deletion.
- Save/load through FastAPI.
- Workflow listing through FastAPI.
- Full workflow execution with topological ordering and cycle detection.
- Barrier semantics: a node runs only after all connected inputs have values.
- Conditional branching: returned `None` or missing output keys do not trigger downstream edges.
- Per-node timeout using a Python subprocess.
- Run report with `success`, `error`, and `skipped` node statuses, outputs, stderr, and duration.
- Canvas coloring after a run: green success, red error, gray skipped.

## Architecture

The frontend stores canvas state in Zustand because the editor has cross-cutting state that is shared by the canvas, sidebar, config panel, and run visualization. Zustand keeps the MVP small without introducing provider nesting or heavier app architecture.

The backend keeps Pydantic models at the API boundary, persists workflows and runs in a JSON file, and delegates execution to a small `WorkflowEngine`. The engine validates graph shape, computes topological order with Kahn's algorithm, tracks received input values, and runs eligible nodes. Code nodes execute through `subprocess.run()` against `sandbox_runner.py`, which exposes a reduced builtins dictionary and enforces a parent-process timeout.

```text
React Flow Canvas -> Zustand Store -> FastAPI -> JsonStore
                                      -> WorkflowEngine -> sandbox subprocess
```

Runtime workflow and run data is stored locally in:

```text
backend/data/flowforge.json
```

This file is ignored by Git because it is local runtime state.

## Starter Scenario

The app opens with a ready-to-run workflow:

```text
Trigger {"score": 75} -> Router -> Output A
                              \-> Output B
```

The Router returns `pass` when `score > 50` and returns `None` for `fail`, so Output A runs and Output B is skipped.

## API

- `POST /api/workflows` saves a workflow.
- `GET /api/workflows` lists saved workflows.
- `GET /api/workflows/{id}` loads a workflow.
- `POST /api/workflows/{id}/run` executes a workflow.
- `GET /api/workflows/{id}/runs/{run_id}` returns a previous run report.

## Manual Demo Checklist

1. Open `http://localhost:5173`.
2. Click `Run` on the starter workflow.
3. Confirm Trigger, Router, and Output A turn green, while Output B turns gray.
4. Select each node and inspect status, outputs, errors, and duration in the right panel.
5. Change the Trigger payload from `{"score": 75}` to `{"score": 25}`.
6. Click `Save`, then `Run`.
7. Confirm Output A is skipped and Output B succeeds.
8. Change a Code Node to raise an exception and confirm the node turns red without crashing the app.
9. Add a Code Node, connect it to an output, save, and run.
10. Save the workflow, copy the workflow id, clear/select the canvas, and load it by id.

## Tests

Backend tests:

```powershell
python -m pytest backend/tests
```

Frontend production build:

```powershell
cd frontend
npm.cmd run build
```

## Tradeoffs

- JSON persistence was chosen over SQLAlchemy/SQLite to fit the 4-6 hour MVP while keeping the storage layer isolated and easy to replace.
- Sandbox security is intentionally basic. It uses a subprocess, reduced builtins, no import builtin, and a timeout. A production version should use container isolation, CPU and memory limits, filesystem/network isolation, and stronger policy controls.
- Execution updates are returned post-run rather than streamed in real time.
- Validation is pragmatic: obvious graph errors are surfaced, but deeper editor validation can be improved.
- Automated coverage focuses on the core engine behavior rather than comprehensive frontend or API tests.

## With More Time

- Replace JSON storage with SQLite and SQLAlchemy migrations.
- Add server-side schema validation for duplicate handles, disconnected required inputs, and unreachable nodes.
- Stream execution progress to the frontend with WebSockets or SSE.
- Add a safer sandbox strategy using containers or a purpose-built runner service.
- Add Playwright coverage for workflow creation, save/load, and run visualization.
- Improve editor affordances such as inline JSON validation and edge labels.
