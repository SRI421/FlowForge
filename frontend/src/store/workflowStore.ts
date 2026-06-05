import { addEdge, applyEdgeChanges, applyNodeChanges, Connection, Edge, Node } from "reactflow";
import { create } from "zustand";
import { RunReport, Workflow, WorkflowNodeData } from "../types/workflow";

const defaultCode = `def execute(inputs: dict) -> dict:
    data = inputs.get("data", {})
    return {"result": data}
`;

const routerCode = `def execute(inputs: dict) -> dict:
    data = inputs.get("data", {})
    if data.get("score", 0) > 50:
        return {"pass": data, "fail": None}
    return {"pass": None, "fail": data}
`;

const starterNodes: Node<WorkflowNodeData>[] = [
  {
    id: "trigger",
    type: "workflowNode",
    position: { x: 60, y: 160 },
    data: {
      label: "Trigger",
      type: "trigger",
      inputs: [],
      outputs: ["data"],
      code: "",
      trigger_payload: { score: 75 }
    }
  },
  {
    id: "router",
    type: "workflowNode",
    position: { x: 360, y: 150 },
    data: {
      label: "Router",
      type: "code",
      inputs: ["data"],
      outputs: ["pass", "fail"],
      code: routerCode,
      trigger_payload: {}
    }
  },
  {
    id: "output-a",
    type: "workflowNode",
    position: { x: 690, y: 80 },
    data: {
      label: "Output A",
      type: "code",
      inputs: ["data"],
      outputs: ["message"],
      code: 'def execute(inputs: dict) -> dict:\n    return {"message": "Passed!"}\n',
      trigger_payload: {}
    }
  },
  {
    id: "output-b",
    type: "workflowNode",
    position: { x: 690, y: 250 },
    data: {
      label: "Output B",
      type: "code",
      inputs: ["data"],
      outputs: ["message"],
      code: 'def execute(inputs: dict) -> dict:\n    return {"message": "Failed!"}\n',
      trigger_payload: {}
    }
  }
];

const starterEdges: Edge[] = [
  { id: "e-trigger-router", source: "trigger", target: "router", sourceHandle: "out:data", targetHandle: "in:data" },
  { id: "e-router-a", source: "router", target: "output-a", sourceHandle: "out:pass", targetHandle: "in:data" },
  { id: "e-router-b", source: "router", target: "output-b", sourceHandle: "out:fail", targetHandle: "in:data" }
];

interface WorkflowState {
  workflowId?: string;
  workflowName: string;
  nodes: Node<WorkflowNodeData>[];
  edges: Edge[];
  selectedNodeId?: string;
  runReport?: RunReport;
  message?: string;
  isRunning: boolean;
  onNodesChange: (changes: Parameters<typeof applyNodeChanges>[0]) => void;
  onEdgesChange: (changes: Parameters<typeof applyEdgeChanges>[0]) => void;
  onConnect: (connection: Connection) => void;
  selectNode: (nodeId?: string) => void;
  addNode: (kind: "trigger" | "code") => void;
  updateNodeData: (nodeId: string, data: Partial<WorkflowNodeData>) => void;
  deleteSelected: () => void;
  saveWorkflow: () => Promise<void>;
  runWorkflow: () => Promise<void>;
  loadWorkflow: (workflowId: string) => Promise<void>;
}

const api = async <T>(url: string, options?: RequestInit): Promise<T> => {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<T>;
};

export const useWorkflowStore = create<WorkflowState>((set, get) => ({
  workflowName: "Score router starter",
  nodes: starterNodes,
  edges: starterEdges,
  isRunning: false,
  onNodesChange: (changes) => set({ nodes: applyNodeChanges(changes, get().nodes) }),
  onEdgesChange: (changes) => set({ edges: applyEdgeChanges(changes, get().edges) }),
  onConnect: (connection) => {
    const id = `e-${connection.source}-${connection.sourceHandle}-${connection.target}-${connection.targetHandle}`;
    set({ edges: addEdge({ ...connection, id }, get().edges) });
  },
  selectNode: (selectedNodeId) => set({ selectedNodeId }),
  addNode: (kind) => {
    const id = `${kind}-${Date.now()}`;
    const next: Node<WorkflowNodeData> = {
      id,
      type: "workflowNode",
      position: { x: 140 + get().nodes.length * 40, y: 120 + get().nodes.length * 30 },
      data: {
        label: kind === "trigger" ? "Trigger" : "Code Node",
        type: kind,
        inputs: kind === "trigger" ? [] : ["data"],
        outputs: kind === "trigger" ? ["data"] : ["result"],
        code: kind === "trigger" ? "" : defaultCode,
        trigger_payload: kind === "trigger" ? { score: 75 } : {}
      }
    };
    set({ nodes: [...get().nodes, next], selectedNodeId: id });
  },
  updateNodeData: (nodeId, data) => {
    set({
      nodes: get().nodes.map((node) =>
        node.id === nodeId ? { ...node, data: { ...node.data, ...data } } : node
      )
    });
  },
  deleteSelected: () => {
    const selectedNodeId = get().selectedNodeId;
    if (!selectedNodeId) return;
    set({
      nodes: get().nodes.filter((node) => node.id !== selectedNodeId),
      edges: get().edges.filter((edge) => edge.source !== selectedNodeId && edge.target !== selectedNodeId),
      selectedNodeId: undefined
    });
  },
  saveWorkflow: async () => {
    const state = get();
    const payload = toWorkflowPayload(state.workflowId, state.workflowName, state.nodes, state.edges);
    const workflow = await api<Workflow>("/api/workflows", {
      method: "POST",
      body: JSON.stringify(payload)
    });
    set({ workflowId: workflow.id, message: `Saved workflow ${workflow.id}` });
  },
  runWorkflow: async () => {
    const state = get();
    set({ isRunning: true, message: undefined });
    try {
      let workflowId = state.workflowId;
      if (!workflowId) {
        await get().saveWorkflow();
        workflowId = get().workflowId;
      } else {
        await get().saveWorkflow();
      }
      const report = await api<RunReport>(`/api/workflows/${workflowId}/run`, { method: "POST" });
      set({ runReport: report, message: `Run ${report.status}: ${report.id}` });
    } finally {
      set({ isRunning: false });
    }
  },
  loadWorkflow: async (workflowId) => {
    const workflow = await api<Workflow>(`/api/workflows/${workflowId}`);
    set({
      workflowId: workflow.id,
      workflowName: workflow.name,
      nodes: workflow.nodes.map((node) => ({
        id: node.id,
        type: "workflowNode",
        position: node.position,
        data: {
          label: node.label,
          type: node.type,
          inputs: node.inputs,
          outputs: node.outputs,
          code: node.code,
          trigger_payload: node.trigger_payload
        }
      })),
      edges: workflow.edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        sourceHandle: `out:${edge.source_output}`,
        targetHandle: `in:${edge.target_input}`
      })),
      runReport: undefined
    });
  }
}));

function toWorkflowPayload(id: string | undefined, name: string, nodes: Node<WorkflowNodeData>[], edges: Edge[]) {
  return {
    id,
    name,
    nodes: nodes.map((node) => ({
      id: node.id,
      type: node.data.type,
      label: node.data.label,
      position: node.position,
      inputs: node.data.inputs,
      outputs: node.data.outputs,
      code: node.data.code,
      trigger_payload: node.data.trigger_payload
    })),
    edges: edges.map((edge) => ({
      id: edge.id,
      source: edge.source,
      target: edge.target,
      source_output: edge.sourceHandle?.replace("out:", "") ?? "data",
      target_input: edge.targetHandle?.replace("in:", "") ?? "data"
    }))
  };
}
