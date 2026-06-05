import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { useEffect, useMemo, useState } from "react";
import { useWorkflowStore } from "../store/workflowStore";

export function ConfigPanel() {
  const selectedNodeId = useWorkflowStore((state) => state.selectedNodeId);
  const node = useWorkflowStore((state) => state.nodes.find((item) => item.id === selectedNodeId));
  const updateNodeData = useWorkflowStore((state) => state.updateNodeData);
  const result = useWorkflowStore((state) =>
    selectedNodeId ? state.runReport?.node_results[selectedNodeId] : undefined
  );
  const [loadId, setLoadId] = useState("");
  const [payloadDraft, setPayloadDraft] = useState("{}");
  const loadWorkflow = useWorkflowStore((state) => state.loadWorkflow);

  const payloadText = useMemo(() => JSON.stringify(node?.data.trigger_payload ?? {}, null, 2), [node]);

  useEffect(() => {
    setPayloadDraft(payloadText);
  }, [payloadText, selectedNodeId]);

  if (!node) {
    return (
      <aside className="configPanel">
        <h2>Workflow</h2>
        <label>
          Load by workflow id
          <div className="loadRow">
            <input value={loadId} onChange={(event) => setLoadId(event.target.value)} placeholder="workflow id" />
            <button onClick={() => loadWorkflow(loadId)}>Load</button>
          </div>
        </label>
      </aside>
    );
  }

  const updateList = (field: "inputs" | "outputs", value: string) => {
    updateNodeData(node.id, {
      [field]: value
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean)
    });
  };

  return (
    <aside className="configPanel">
      <h2>{node.data.label}</h2>
      <label>
        Label
        <input value={node.data.label} onChange={(event) => updateNodeData(node.id, { label: event.target.value })} />
      </label>
      {node.data.type === "code" ? (
        <label>
          Inputs
          <input value={node.data.inputs.join(", ")} onChange={(event) => updateList("inputs", event.target.value)} />
        </label>
      ) : null}
      <label>
        Outputs
        <input value={node.data.outputs.join(", ")} onChange={(event) => updateList("outputs", event.target.value)} />
      </label>
      {node.data.type === "trigger" ? (
        <label>
          Static JSON payload
          <textarea
            value={payloadDraft}
            onChange={(event) => {
              setPayloadDraft(event.target.value);
              try {
                updateNodeData(node.id, { trigger_payload: JSON.parse(event.target.value) });
              } catch {
                // Keep the draft editable; the last valid JSON value remains in node state.
              }
            }}
          />
        </label>
      ) : (
        <label className="editorLabel">
          Python code
          <CodeMirror
            value={node.data.code}
            minHeight="280px"
            extensions={[python()]}
            onChange={(value) => updateNodeData(node.id, { code: value })}
          />
        </label>
      )}
      {result ? (
        <section className="runDetails">
          <h3>Last run</h3>
          <div className={`statusPill ${result.status}`}>{result.status}</div>
          <div>{Math.round(result.duration_ms)}ms</div>
          {result.error ? <pre>{result.error}</pre> : null}
          {result.stderr ? <pre>{result.stderr}</pre> : null}
          <pre>{JSON.stringify(result.outputs, null, 2)}</pre>
        </section>
      ) : null}
    </aside>
  );
}
