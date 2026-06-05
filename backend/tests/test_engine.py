from app.engine import WorkflowEngine
from app.models import Position, Workflow, WorkflowEdge, WorkflowNode


def test_branching_skips_untriggered_output_node():
    workflow = Workflow(
        id="wf-test",
        name="Branching",
        nodes=[
            WorkflowNode(
                id="trigger",
                type="trigger",
                label="Trigger",
                outputs=["data"],
                trigger_payload={"score": 75},
            ),
            WorkflowNode(
                id="router",
                type="code",
                label="Router",
                position=Position(x=200, y=0),
                inputs=["data"],
                outputs=["pass", "fail"],
                code="""
def execute(inputs: dict) -> dict:
    data = inputs.get("data", {})
    if data.get("score", 0) > 50:
        return {"pass": data, "fail": None}
    return {"pass": None, "fail": data}
""",
            ),
            WorkflowNode(
                id="out-a",
                type="code",
                label="Output A",
                inputs=["data"],
                outputs=["message"],
                code='def execute(inputs: dict) -> dict:\n    return {"message": "Passed!"}',
            ),
            WorkflowNode(
                id="out-b",
                type="code",
                label="Output B",
                inputs=["data"],
                outputs=["message"],
                code='def execute(inputs: dict) -> dict:\n    return {"message": "Failed!"}',
            ),
        ],
        edges=[
            WorkflowEdge(id="e1", source="trigger", target="router", source_output="data", target_input="data"),
            WorkflowEdge(id="e2", source="router", target="out-a", source_output="pass", target_input="data"),
            WorkflowEdge(id="e3", source="router", target="out-b", source_output="fail", target_input="data"),
        ],
    )

    report = WorkflowEngine(timeout_seconds=2).run(workflow)

    assert report.node_results["out-a"].status == "success"
    assert report.node_results["out-b"].status == "skipped"


def test_cycle_marks_workflow_as_error():
    workflow = Workflow(
        id="wf-cycle",
        nodes=[
            WorkflowNode(id="a", type="code", label="A"),
            WorkflowNode(id="b", type="code", label="B"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="a", target="b", source_output="data", target_input="data"),
            WorkflowEdge(id="e2", source="b", target="a", source_output="data", target_input="data"),
        ],
    )

    report = WorkflowEngine().run(workflow)

    assert report.status == "error"
    assert report.node_results["a"].status == "error"
