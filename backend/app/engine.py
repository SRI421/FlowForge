from __future__ import annotations

import json
import subprocess
import sys
import time
from collections import defaultdict, deque
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models import NodeRunResult, RunReport, Workflow, WorkflowEdge, WorkflowNode


DEFAULT_TIMEOUT_SECONDS = 5


class WorkflowExecutionError(Exception):
    pass


class WorkflowEngine:
    def __init__(self, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS):
        self.timeout_seconds = timeout_seconds
        self.runner_path = Path(__file__).with_name("sandbox_runner.py")

    def run(self, workflow: Workflow) -> RunReport:
        start = time.perf_counter()
        report = RunReport(workflow_id=workflow.id)
        node_map = {node.id: node for node in workflow.nodes}
        incoming = _incoming_edges(workflow.edges)
        outgoing = _outgoing_edges(workflow.edges)

        try:
            order = _topological_order(workflow.nodes, workflow.edges)
        except WorkflowExecutionError as exc:
            report.status = "error"
            for node in workflow.nodes:
                report.node_results[node.id] = NodeRunResult(
                    node_id=node.id,
                    status="error",
                    error=str(exc),
                )
            report.finished_at = datetime.now(UTC)
            return report

        received: dict[str, dict[str, Any]] = defaultdict(dict)
        triggered_nodes: set[str] = {node.id for node in workflow.nodes if node.type == "trigger"}

        for node_id in order:
            node = node_map[node_id]
            required_inputs = {edge.target_input for edge in incoming[node_id]}
            has_all_inputs = required_inputs.issubset(received[node_id].keys())
            should_run = node.type == "trigger" or (node_id in triggered_nodes and has_all_inputs)

            if not should_run:
                report.node_results[node_id] = NodeRunResult(node_id=node_id, status="skipped")
                continue

            result = self._run_node(node, dict(received[node_id]))
            report.node_results[node_id] = result

            if result.status != "success":
                report.status = "error"
                continue

            for edge in outgoing[node_id]:
                if edge.source_output not in result.outputs:
                    continue
                received[edge.target][edge.target_input] = result.outputs[edge.source_output]
                triggered_nodes.add(edge.target)

        report.finished_at = datetime.now(UTC)
        if any(result.status == "error" for result in report.node_results.values()):
            report.status = "error"
        # Keep the total run measurable for future extension without widening the API today.
        _ = time.perf_counter() - start
        return report

    def _run_node(self, node: WorkflowNode, inputs: dict[str, Any]) -> NodeRunResult:
        start = time.perf_counter()
        if node.type == "trigger":
            output_name = node.outputs[0] if node.outputs else "data"
            return NodeRunResult(
                node_id=node.id,
                status="success",
                outputs={output_name: node.trigger_payload},
                duration_ms=_elapsed_ms(start),
            )

        payload = {
            "code": node.code,
            "inputs": inputs,
            "outputs": node.outputs,
        }
        try:
            completed = subprocess.run(
                [sys.executable, str(self.runner_path)],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return NodeRunResult(
                node_id=node.id,
                status="error",
                error=f"Node timed out after {self.timeout_seconds} seconds",
                duration_ms=_elapsed_ms(start),
            )

        stdout = completed.stdout.strip().splitlines()
        last_line = stdout[-1] if stdout else "{}"
        try:
            data = json.loads(last_line)
        except json.JSONDecodeError:
            data = {"ok": False, "error": "Sandbox returned invalid JSON"}

        if completed.returncode != 0 or not data.get("ok"):
            return NodeRunResult(
                node_id=node.id,
                status="error",
                error=data.get("error", "User code failed"),
                stderr=data.get("traceback") or completed.stderr,
                duration_ms=_elapsed_ms(start),
            )

        return NodeRunResult(
            node_id=node.id,
            status="success",
            outputs=data.get("outputs", {}),
            stderr=completed.stderr.strip() or None,
            duration_ms=_elapsed_ms(start),
        )


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 2)


def _incoming_edges(edges: list[WorkflowEdge]) -> dict[str, list[WorkflowEdge]]:
    incoming: dict[str, list[WorkflowEdge]] = defaultdict(list)
    for edge in edges:
        incoming[edge.target].append(edge)
    return incoming


def _outgoing_edges(edges: list[WorkflowEdge]) -> dict[str, list[WorkflowEdge]]:
    outgoing: dict[str, list[WorkflowEdge]] = defaultdict(list)
    for edge in edges:
        outgoing[edge.source].append(edge)
    return outgoing


def _topological_order(nodes: list[WorkflowNode], edges: list[WorkflowEdge]) -> list[str]:
    node_ids = {node.id for node in nodes}
    indegree = {node.id: 0 for node in nodes}
    adjacency: dict[str, list[str]] = defaultdict(list)

    for edge in edges:
        if edge.source not in node_ids or edge.target not in node_ids:
            raise WorkflowExecutionError(f"Edge {edge.id} references a missing node")
        adjacency[edge.source].append(edge.target)
        indegree[edge.target] += 1

    queue = deque([node_id for node_id, degree in indegree.items() if degree == 0])
    order: list[str] = []

    while queue:
        node_id = queue.popleft()
        order.append(node_id)
        for neighbor in adjacency[node_id]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.append(neighbor)

    if len(order) != len(nodes):
        raise WorkflowExecutionError("Workflow contains a cycle")
    return order
