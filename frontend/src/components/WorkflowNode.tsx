import { Handle, NodeProps, Position } from "reactflow";
import { useWorkflowStore } from "../store/workflowStore";
import { WorkflowNodeData } from "../types/workflow";

const statusClass = {
  success: "nodeSuccess",
  error: "nodeError",
  skipped: "nodeSkipped"
};

export function WorkflowNode({ id, data, selected }: NodeProps<WorkflowNodeData>) {
  const result = useWorkflowStore((state) => state.runReport?.node_results[id]);
  const className = ["workflowNode", selected ? "selected" : "", result ? statusClass[result.status] : ""]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={className}>
      <div className="nodeHeader">
        <span>{data.label}</span>
        <small>{data.type}</small>
      </div>
      <div className="handleRows">
        <div>
          {data.inputs.map((input) => (
            <div className="handleLabel inputLabel" key={input}>
              <Handle type="target" id={`in:${input}`} position={Position.Left} />
              {input}
            </div>
          ))}
        </div>
        <div>
          {data.outputs.map((output) => (
            <div className="handleLabel outputLabel" key={output}>
              {output}
              <Handle type="source" id={`out:${output}`} position={Position.Right} />
            </div>
          ))}
        </div>
      </div>
      {result ? <div className="nodeFooter">{result.status} · {Math.round(result.duration_ms)}ms</div> : null}
    </div>
  );
}
