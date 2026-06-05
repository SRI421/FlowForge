import { useWorkflowStore } from "../store/workflowStore";

export function Sidebar() {
  const addNode = useWorkflowStore((state) => state.addNode);
  const saveWorkflow = useWorkflowStore((state) => state.saveWorkflow);
  const runWorkflow = useWorkflowStore((state) => state.runWorkflow);
  const deleteSelected = useWorkflowStore((state) => state.deleteSelected);
  const isRunning = useWorkflowStore((state) => state.isRunning);
  const message = useWorkflowStore((state) => state.message);

  return (
    <aside className="sidebar">
      <div>
        <h1>FlowForge</h1>
        <p>Mini workflow automation engine</p>
      </div>
      <button onClick={() => addNode("trigger")}>+ Trigger Node</button>
      <button onClick={() => addNode("code")}>+ Code Node</button>
      <button onClick={deleteSelected}>Delete selected</button>
      <div className="spacer" />
      <button onClick={saveWorkflow}>Save</button>
      <button className="primary" onClick={runWorkflow} disabled={isRunning}>
        {isRunning ? "Running..." : "Run"}
      </button>
      {message ? <div className="message">{message}</div> : null}
    </aside>
  );
}
