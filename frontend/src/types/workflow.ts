export type NodeKind = "trigger" | "code";
export type NodeStatus = "success" | "error" | "skipped";

export interface WorkflowNodeData {
  label: string;
  type: NodeKind;
  inputs: string[];
  outputs: string[];
  code: string;
  trigger_payload: unknown;
}

export interface WorkflowNode {
  id: string;
  type: NodeKind;
  label: string;
  position: { x: number; y: number };
  inputs: string[];
  outputs: string[];
  code: string;
  trigger_payload: unknown;
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  source_output: string;
  target_input: string;
}

export interface Workflow {
  id: string;
  name: string;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  updated_at?: string;
}

export interface NodeRunResult {
  node_id: string;
  status: NodeStatus;
  outputs: Record<string, unknown>;
  error?: string | null;
  stderr?: string | null;
  duration_ms: number;
}

export interface RunReport {
  id: string;
  workflow_id: string;
  status: "success" | "error";
  node_results: Record<string, NodeRunResult>;
}
