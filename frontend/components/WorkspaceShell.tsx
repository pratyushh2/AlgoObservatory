"use client";

import { Activity, BookOpen, FlaskConical, GitCompare, Network, Play } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ConfigPanel, type AlgorithmId, type SimulationConfig } from "@/components/ConfigPanel";
import { DecisionInspector } from "@/components/DecisionInspector";
import { ExecutionTimeline } from "@/components/ExecutionTimeline";
import { SnapshotPlayer } from "@/components/SnapshotPlayer";
import { VisualizationPanel } from "@/components/VisualizationPanel";
import { api, type Example, type SimulationRun } from "@/lib/api";

const defaultConfig: SimulationConfig = {
  processes: [{ pid: "P1", arrival_time: 0, burst_time: 7, priority: 3 }, { pid: "P2", arrival_time: 1, burst_time: 3, priority: 2 }],
  time_quantum: 4, quantums: [2, 4], aging_threshold: null, boost_rule: "to_top", preemptive: true,
  nodes: ["A", "B", "C"], edges: [{ source: "A", target: "B", weight: 2, directed: false }, { source: "B", target: "C", weight: 3, directed: false }], source: "A", max_rounds: 32,
};

const labels: Record<AlgorithmId, string> = { "round-robin": "Round Robin", mlfq: "MLFQ", priority: "Priority", dijkstra: "Dijkstra", "distance-vector": "Distance Vector" };

function configFromExample(config: Record<string, unknown>): SimulationConfig {
  return { ...defaultConfig, ...(config as Partial<SimulationConfig>), processes: (config.processes as SimulationConfig["processes"] | undefined) ?? defaultConfig.processes, edges: (config.edges as SimulationConfig["edges"] | undefined) ?? defaultConfig.edges, nodes: (config.nodes as string[] | undefined) ?? defaultConfig.nodes };
}

export function WorkspaceShell() {
  const [algorithm, setAlgorithm] = useState<AlgorithmId>("round-robin");
  const [config, setConfig] = useState<SimulationConfig>(defaultConfig);
  const [examples, setExamples] = useState<Example[]>([]);
  const [run, setRun] = useState<SimulationRun | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingExamples, setLoadingExamples] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [snapshotIndex, setSnapshotIndex] = useState(0);

  async function loadExamples() {
    setLoadingExamples(true);
    try { setExamples((await api.examples(algorithm)).examples); } catch (caught) { setError(caught instanceof Error ? caught.message : "Unable to load examples"); } finally { setLoadingExamples(false); }
  }

  useEffect(() => { setExamples([]); void loadExamples(); }, [algorithm]);

  function validate(): string | null {
    const isRouting = algorithm === "dijkstra" || algorithm === "distance-vector";
    if (!isRouting && !config.processes.length) return "At least one process is required.";
    if (!isRouting && new Set(config.processes.map((process) => process.pid.trim())).size !== config.processes.length) return "Process IDs must be unique and non-empty.";
    if (!isRouting && config.processes.some((process) => process.arrival_time < 0 || process.burst_time <= 0)) return "Arrival times must be non-negative and burst times must be greater than zero.";
    if (algorithm === "round-robin" && config.time_quantum <= 0) return "Time quantum must be greater than zero.";
    if (algorithm === "mlfq" && (!config.quantums.length || config.quantums.some((quantum) => quantum <= 0))) return "Every MLFQ quantum must be greater than zero.";
    if (isRouting && (!config.nodes.length || !config.source.trim())) return "Nodes and a source node are required.";
    if (algorithm === "dijkstra" && !config.nodes.includes(config.source.trim())) return "Source must be one of the graph nodes.";
    if (isRouting && config.edges.some((edge) => !edge.source.trim() || !edge.target.trim() || edge.weight < 0 || !Number.isFinite(edge.weight))) return "Edges need valid endpoints and finite non-negative weights.";
    return null;
  }

  async function runSimulation() {
    const validationError = validate();
    if (validationError) { setError(validationError); return; }
    setLoading(true); setError(null);
    try {
      const processes = config.processes.map(({ pid, arrival_time, burst_time, priority }) => ({ pid, arrival_time, burst_time, priority }));
      let result: SimulationRun;
      if (algorithm === "round-robin") result = await api.roundRobin({ processes, time_quantum: config.time_quantum });
      else if (algorithm === "mlfq") result = await api.mlfq({ processes, quantums: config.quantums, aging_threshold: config.aging_threshold, boost_rule: config.boost_rule });
      else if (algorithm === "priority") result = await api.priority({ processes, preemptive: config.preemptive });
      else if (algorithm === "dijkstra") result = await api.dijkstra({ nodes: config.nodes, edges: config.edges, source: config.source.trim() });
      else result = await api.distanceVector({ nodes: config.nodes, edges: config.edges, max_rounds: config.max_rounds });
      setRun(result); setSnapshotIndex(0);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Unable to reach the simulation engine"); } finally { setLoading(false); }
  }

  function selectAlgorithm(next: AlgorithmId) { setAlgorithm(next); setConfig(defaultConfig); setRun(null); setError(null); }

  return <main className="shell"><header className="topbar"><div className="brand"><span className="brand-mark">[//]</span><span>ALGO OBSERVATORY</span></div><div className="top-actions"><button className="button">COMPARE</button><button className="button primary" onClick={runSimulation} disabled={loading}><Play size={13} /> {loading ? "RUNNING" : "RUN"}</button></div></header><div className="workspace">
    <aside className="sidebar"><p className="eyebrow">WORKSPACE</p><section className="nav-group"><p className="nav-label">CPU SCHEDULING</p><NavButton icon={<Activity size={13} />} active={algorithm === "round-robin"} onClick={() => selectAlgorithm("round-robin")}>Round Robin</NavButton><NavButton active={algorithm === "mlfq"} onClick={() => selectAlgorithm("mlfq")}>MLFQ</NavButton><NavButton active={algorithm === "priority"} onClick={() => selectAlgorithm("priority")}>Priority</NavButton></section><section className="nav-group"><p className="nav-label">NETWORK ROUTING</p><NavButton icon={<Network size={13} />} active={algorithm === "dijkstra"} onClick={() => selectAlgorithm("dijkstra")}>Dijkstra</NavButton><NavButton active={algorithm === "distance-vector"} onClick={() => selectAlgorithm("distance-vector")}>Distance Vector</NavButton></section><section className="nav-group"><p className="nav-label">EXPERIMENTS</p><NavLink icon={<BookOpen size={13} />} href="/">Saved Runs</NavLink><NavLink icon={<GitCompare size={13} />} href="/compare">Comparisons</NavLink><NavLink icon={<FlaskConical size={13} />} href="/lab">Algorithm Lab</NavLink></section></aside>
    <section className="main"><div className="main-header"><div><h1>Algorithms, made observable.</h1><p className="subhead">Trace every decision. Inspect every state. Understand why it happened.</p></div><span className="status">{loading ? "EXECUTING" : "SIMULATION ENGINE READY"}</span></div><div className="panel"><div className="panel-heading">SIMULATION VIEW / {labels[algorithm].toUpperCase()}</div><div className="panel-body"><ConfigPanel algorithm={algorithm} config={config} examples={examples} loadingExamples={loadingExamples} onChange={setConfig} onLoadExamples={loadExamples} onLoadExample={(example) => setConfig(configFromExample(example.config))} /><VisualizationPanel algorithm={algorithm} run={run} index={snapshotIndex} edges={config.edges} /><div className="run-row"><span>{loading ? `EXECUTING / ${run?.snapshots.length ?? 0} STATES GENERATED` : run ? `${run.snapshots.length} SNAPSHOTS READY` : "Configure an algorithm, then run the simulation."}</span><button className="button primary" onClick={runSimulation} disabled={loading}>{loading ? "RUNNING" : "RUN SIMULATION"}</button></div>{error && <p className="error-message">SIMULATION FAILED: {error}</p>}<SnapshotPlayer snapshots={run?.snapshots ?? []} index={snapshotIndex} onIndexChange={setSnapshotIndex} /></div></div>{run && <ExecutionTimeline snapshots={run.snapshots as { step: number; event: string; event_kind: string; time?: number; round?: number | null }[]} index={snapshotIndex} onIndexChange={setSnapshotIndex} routing={algorithm === "dijkstra" || algorithm === "distance-vector"} />}</section>
    <DecisionInspector run={run} index={snapshotIndex} />
  </div></main>;
}

function NavButton({ children, icon, active, onClick }: { children: React.ReactNode; icon?: React.ReactNode; active?: boolean; onClick: () => void }) { return <button className={`nav-item${active ? " active" : ""}`} onClick={onClick}>{icon}{children}</button>; }
function NavLink({ children, icon, href }: { children: React.ReactNode; icon?: React.ReactNode; href: string }) { return <Link className="nav-item" href={href}>{icon}{children}</Link>; }
