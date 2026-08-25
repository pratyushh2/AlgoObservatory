"use client";

import { Plus, Trash2 } from "lucide-react";
import type { Example } from "@/lib/api";

export type AlgorithmId = "round-robin" | "mlfq" | "priority" | "dijkstra" | "distance-vector";
export type ProcessDraft = { pid: string; arrival_time: number; burst_time: number; priority: number };
export type EdgeDraft = { source: string; target: string; weight: number; directed: boolean };
export type SimulationConfig = {
  processes: ProcessDraft[];
  time_quantum: number;
  quantums: number[];
  aging_threshold: number | null;
  boost_rule: "to_top" | "up_one";
  preemptive: boolean;
  nodes: string[];
  edges: EdgeDraft[];
  source: string;
  max_rounds: number;
};

type Props = {
  algorithm: AlgorithmId;
  config: SimulationConfig;
  examples: Example[];
  loadingExamples: boolean;
  onChange: (config: SimulationConfig) => void;
  onLoadExamples: () => void;
  onLoadExample: (example: Example) => void;
};

const updateProcess = (config: SimulationConfig, index: number, key: keyof ProcessDraft, value: string) => {
  const processes = config.processes.map((process, processIndex) => processIndex === index ? { ...process, [key]: key === "pid" ? value : Number(value) } : process);
  return { ...config, processes };
};

export function ConfigPanel({ algorithm, config, examples, loadingExamples, onChange, onLoadExamples, onLoadExample }: Props) {
  const isRouting = algorithm === "dijkstra" || algorithm === "distance-vector";
  return (
    <div className="config-panel">
      <div className="config-toolbar">
        <span className="eyebrow">INPUT CONFIGURATION</span>
        <div className="example-controls">
          <select className="select" defaultValue="" onChange={(event) => {
            const example = examples.find((item) => item.id === event.target.value);
            if (example) onLoadExample(example);
          }}>
            <option value="">{loadingExamples ? "LOADING EXAMPLES" : "LOAD EXAMPLE"}</option>
            {examples.map((example) => <option key={example.id} value={example.id}>{example.title}</option>)}
          </select>
          <button className="button" onClick={onLoadExamples}>REFRESH</button>
        </div>
      </div>
      {isRouting ? <RoutingFields algorithm={algorithm} config={config} onChange={onChange} /> : <SchedulingFields algorithm={algorithm} config={config} onChange={onChange} />}
    </div>
  );
}

function SchedulingFields({ algorithm, config, onChange }: Pick<Props, "algorithm" | "config" | "onChange">) {
  return <>
    <div className="table-wrap"><table className="process-table"><thead><tr><th>PID</th><th>ARRIVAL</th><th>BURST</th>{algorithm === "priority" && <th>PRIORITY</th>}<th /></tr></thead><tbody>
      {config.processes.map((process, index) => <tr key={`${process.pid}-${index}`}>
        <td><input value={process.pid} onChange={(event) => onChange(updateProcess(config, index, "pid", event.target.value))} /></td>
        <td><input type="number" min="0" value={process.arrival_time} onChange={(event) => onChange(updateProcess(config, index, "arrival_time", event.target.value))} /></td>
        <td><input type="number" min="1" value={process.burst_time} onChange={(event) => onChange(updateProcess(config, index, "burst_time", event.target.value))} /></td>
        {algorithm === "priority" && <td><input type="number" value={process.priority} onChange={(event) => onChange(updateProcess(config, index, "priority", event.target.value))} /></td>}
        <td><button className="icon-button" title={`Delete ${process.pid}`} onClick={() => onChange({ ...config, processes: config.processes.filter((_, processIndex) => processIndex !== index) })}><Trash2 size={14} /></button></td>
      </tr>)}
    </tbody></table></div>
    <button className="add-row" onClick={() => onChange({ ...config, processes: [...config.processes, { pid: `P${config.processes.length + 1}`, arrival_time: 0, burst_time: 4, priority: 1 }] })}><Plus size={14} /> ADD PROCESS</button>
    <div className="parameter-grid">
      {algorithm === "round-robin" && <label>TIME QUANTUM<input type="number" min="1" value={config.time_quantum} onChange={(event) => onChange({ ...config, time_quantum: Number(event.target.value) })} /></label>}
      {algorithm === "mlfq" && <><label>QUEUE QUANTUMS<input value={config.quantums.join(", ")} onChange={(event) => onChange({ ...config, quantums: event.target.value.split(",").map(Number).filter((value) => !Number.isNaN(value)) })} /></label><label>AGING THRESHOLD<input type="number" min="1" value={config.aging_threshold ?? ""} placeholder="disabled" onChange={(event) => onChange({ ...config, aging_threshold: event.target.value ? Number(event.target.value) : null })} /></label><label>BOOST RULE<select value={config.boost_rule} onChange={(event) => onChange({ ...config, boost_rule: event.target.value as SimulationConfig["boost_rule"] })}><option value="to_top">TO TOP</option><option value="up_one">UP ONE</option></select></label></>}
      {algorithm === "priority" && <label className="toggle-label">PREEMPTIVE<input type="checkbox" checked={config.preemptive} onChange={(event) => onChange({ ...config, preemptive: event.target.checked })} /></label>}
    </div>
  </>;
}

function RoutingFields({ algorithm, config, onChange }: Pick<Props, "algorithm" | "config" | "onChange">) {
  return <>
    <label className="wide-field">NODES, COMMA SEPARATED<input value={config.nodes.join(", ")} onChange={(event) => onChange({ ...config, nodes: event.target.value.split(",").map((node) => node.trim()).filter(Boolean) })} /></label>
    <div className="table-wrap"><table className="process-table"><thead><tr><th>SOURCE</th><th>TARGET</th><th>WEIGHT</th><th>DIRECTED</th><th /></tr></thead><tbody>{config.edges.map((edge, index) => <tr key={`${edge.source}-${edge.target}-${index}`}><td><input value={edge.source} onChange={(event) => onChange({ ...config, edges: config.edges.map((item, edgeIndex) => edgeIndex === index ? { ...item, source: event.target.value } : item) })} /></td><td><input value={edge.target} onChange={(event) => onChange({ ...config, edges: config.edges.map((item, edgeIndex) => edgeIndex === index ? { ...item, target: event.target.value } : item) })} /></td><td><input type="number" min="0" step="any" value={edge.weight} onChange={(event) => onChange({ ...config, edges: config.edges.map((item, edgeIndex) => edgeIndex === index ? { ...item, weight: Number(event.target.value) } : item) })} /></td><td><input type="checkbox" checked={edge.directed} onChange={(event) => onChange({ ...config, edges: config.edges.map((item, edgeIndex) => edgeIndex === index ? { ...item, directed: event.target.checked } : item) })} /></td><td><button className="icon-button" title="Delete edge" onClick={() => onChange({ ...config, edges: config.edges.filter((_, edgeIndex) => edgeIndex !== index) })}><Trash2 size={14} /></button></td></tr>)}</tbody></table></div>
    <button className="add-row" onClick={() => onChange({ ...config, edges: [...config.edges, { source: config.nodes[0] ?? "A", target: config.nodes[1] ?? "B", weight: 1, directed: false }] })}><Plus size={14} /> ADD EDGE</button>
    <div className="parameter-grid"><label>SOURCE NODE<input value={config.source} onChange={(event) => onChange({ ...config, source: event.target.value })} /></label>{algorithm === "distance-vector" && <label>MAX ROUNDS<input type="number" min="1" value={config.max_rounds} onChange={(event) => onChange({ ...config, max_rounds: Number(event.target.value) })} /></label>}</div>
  </>;
}
