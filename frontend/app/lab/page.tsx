"use client";

import Link from "next/link";
import { ArrowLeft, FlaskConical, Play } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";

const workload = [{ pid: "P1", arrival_time: 0, burst_time: 24 }, { pid: "P2", arrival_time: 0, burst_time: 3 }, { pid: "P3", arrival_time: 0, burst_time: 3 }];
const quantumOptions = [1, 2, 4, 6, 8];
type Result = { quantum: number; waiting: number; turnaround: number; utilization: number; switches: number };

export default function LabPage() {
  const [results, setResults] = useState<Result[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function runSweep() {
    setRunning(true); setError(null);
    try {
      const next = await Promise.all(quantumOptions.map(async (quantum) => { const run = await api.roundRobin({ processes: workload, time_quantum: quantum }); const summary = run.summary as Record<string, number>; return { quantum, waiting: summary.average_waiting_time, turnaround: summary.average_turnaround_time, utilization: summary.cpu_utilization, switches: summary.context_switches }; }));
      setResults(next);
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Experiment failed"); } finally { setRunning(false); }
  }
  return <main className="shell"><header className="topbar"><div className="brand"><span className="brand-mark">[//]</span><span>ALGO OBSERVATORY / ALGORITHM LAB</span></div><Link className="button" href="/" aria-label="Back to workspace"><ArrowLeft size={14} /> WORKSPACE</Link></header><section className="lab-page"><div className="lab-header"><span className="status"><FlaskConical size={14} /> EXPERIMENTAL WORKSPACE</span><h1>Parameter sweeps, grounded in runs.</h1><p className="subhead">Measure how Round Robin quantum changes the backend-computed execution metrics.</p></div><div className="panel lab-panel"><div className="panel-heading">ROUND ROBIN / QUANTUM SWEEP</div><div className="panel-body"><div className="sweep-control"><div><span className="eyebrow">QUANTUM VALUES</span><div className="token-row">{quantumOptions.map((quantum) => <b key={quantum}>q={quantum}</b>)}</div></div><button className="button primary" onClick={runSweep} disabled={running}><Play size={13} /> {running ? "RUNNING SWEEP" : "RUN EXPERIMENT"}</button></div>{error && <p className="error-message">EXPERIMENT FAILED: {error}</p>}{results.length > 0 && <div className="lab-results"><div className="lab-result-header"><span>QUANTUM</span><span>AVG WAIT</span><span>AVG TURNAROUND</span><span>CPU UTIL.</span><span>CONTEXT SWITCHES</span></div>{results.map((result) => <div className="lab-result-row" key={result.quantum}><strong>q={result.quantum}</strong><span>{result.waiting.toFixed(2)}</span><span>{result.turnaround.toFixed(2)}</span><span>{(result.utilization * 100).toFixed(0)}%</span><span>{result.switches}</span></div>)}</div>}</div></div></section></main>;
}
