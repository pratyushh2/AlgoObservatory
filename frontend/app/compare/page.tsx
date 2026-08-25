"use client";

import Link from "next/link";
import { ArrowLeft, GitCompare } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type SimulationRun } from "@/lib/api";

const processes = [{ pid: "P1", arrival_time: 0, burst_time: 7, priority: 1 }, { pid: "P2", arrival_time: 1, burst_time: 3, priority: 3 }, { pid: "P3", arrival_time: 2, burst_time: 2, priority: 2 }];
export default function ComparePage() {
  const [roundRobin, setRoundRobin] = useState<SimulationRun | null>(null);
  const [priority, setPriority] = useState<SimulationRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { Promise.all([api.roundRobin({ processes, time_quantum: 2 }), api.priority({ processes, preemptive: true })]).then(([rr, pr]) => { setRoundRobin(rr); setPriority(pr); }).catch((caught) => setError(caught instanceof Error ? caught.message : "Comparison failed")); }, []);
  const divergence = roundRobin && priority ? roundRobin.snapshots.findIndex((snapshot, index) => JSON.stringify(snapshot) !== JSON.stringify(priority.snapshots[index])) : -1;
  return <main className="shell"><header className="topbar"><div className="brand"><span className="brand-mark">[//]</span><span>ALGO OBSERVATORY / COMPARE</span></div><Link className="button" href="/"><ArrowLeft size={14} /> WORKSPACE</Link></header><section className="compare-page"><div className="lab-header"><span className="status"><GitCompare size={14} /> LIVE COMPARISON</span><h1>Two policies. One workload.</h1><p className="subhead">Aligned real backend traces reveal where scheduling decisions diverge.</p></div>{error && <p className="error-message">COMPARISON FAILED: {error}</p>}{!roundRobin && !error && <p className="inspector-copy">RUNNING BOTH SIMULATIONS...</p>}{roundRobin && priority && <><div className="divergence"><span>DECISION DIVERGENCE</span><strong>FIRST DIVERGENCE AT SNAPSHOT {divergence + 1}</strong><p>Round Robin and Priority use the same processes but select according to different policies.</p></div><div className="compare-grid"><CompareTrace title="ROUND ROBIN" run={roundRobin} /><CompareTrace title="PREEMPTIVE PRIORITY" run={priority} /></div></>}</section></main>;
}
function CompareTrace({ title, run }: { title: string; run: SimulationRun }) { return <div className="panel"><div className="panel-heading">{title}<span className="trace-count">{run.snapshots.length} STEPS</span></div><div className="compare-trace">{run.snapshots.slice(0, 12).map((snapshot) => <div className="compare-row" key={snapshot.step}><b>{String(snapshot.step).padStart(2, "0")}</b><span>{snapshot.event_kind}</span><em>{snapshot.event}</em></div>)}</div><div className="compare-metrics">{Object.entries(run.summary).filter(([, value]) => typeof value === "number").slice(0, 4).map(([key, value]) => <span key={key}>{key.replaceAll("_", " ")} <b>{String(value)}</b></span>)}</div></div>; }
