import type { RoutingSnapshot, SchedulingSnapshot, SimulationRun } from "@/lib/api";
import type { AlgorithmId, EdgeDraft } from "@/components/ConfigPanel";
import { CpuVisualization } from "@/components/CpuVisualization";
import { RoutingVisualization } from "@/components/RoutingVisualization";

type Props = { algorithm: AlgorithmId; run: SimulationRun | null; index: number; edges: EdgeDraft[] };

export function VisualizationPanel({ algorithm, run, index, edges }: Props) {
  if (!run) return <div className="visual-empty">RUN A SIMULATION TO INSPECT ALGORITHM STATE.</div>;
  const snapshot = run.snapshots[index];
  if (!snapshot) return null;
  if (algorithm === "dijkstra") return <RoutingVisualization snapshot={snapshot as RoutingSnapshot} run={run} edges={edges} />;
  if (algorithm === "distance-vector") return <RoutingVisualization snapshot={snapshot as RoutingSnapshot} run={run} distanceVector />;
  return <CpuVisualization snapshot={snapshot as SchedulingSnapshot} run={run} mlfq={algorithm === "mlfq"} />;
}
