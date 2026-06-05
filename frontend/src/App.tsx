import ReactFlow, { Background, Controls, MiniMap, NodeTypes } from "reactflow";
import "reactflow/dist/style.css";
import { ConfigPanel } from "./components/ConfigPanel";
import { Sidebar } from "./components/Sidebar";
import { WorkflowNode } from "./components/WorkflowNode";
import { useWorkflowStore } from "./store/workflowStore";
import "./styles.css";

const nodeTypes: NodeTypes = { workflowNode: WorkflowNode };

export default function App() {
  const nodes = useWorkflowStore((state) => state.nodes);
  const edges = useWorkflowStore((state) => state.edges);
  const onNodesChange = useWorkflowStore((state) => state.onNodesChange);
  const onEdgesChange = useWorkflowStore((state) => state.onEdgesChange);
  const onConnect = useWorkflowStore((state) => state.onConnect);
  const selectNode = useWorkflowStore((state) => state.selectNode);

  return (
    <main className="appShell">
      <Sidebar />
      <section className="canvas">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={(_, node) => selectNode(node.id)}
          onPaneClick={() => selectNode(undefined)}
          fitView
        >
          <Background gap={24} />
          <Controls />
          <MiniMap zoomable pannable />
        </ReactFlow>
      </section>
      <ConfigPanel />
    </main>
  );
}
