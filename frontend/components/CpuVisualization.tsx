import type { SchedulingSnapshot, SimulationRun } from "@/lib/api";

type Props = { snapshot: SchedulingSnapshot; run: SimulationRun; mlfq?: boolean };

export function CpuVisualization({ snapshot, run, mlfq = false }: Props) {
  const gantt = run.gantt ?? [];
  const maxTime = Math.max(...gantt.map((segment) => segment.end), 1);
  return <div className="visual-stack">
    <div className="viz-summary"><span>TIME <strong>{snapshot.time}</strong></span><span>CPU <strong className="accent">{snapshot.running ?? "IDLE"}</strong></span><span>EVENT <strong>{snapshot.event_kind.toUpperCase()}</strong></span></div>
    <div className="viz-section"><div className="viz-label">CPU TIMELINE</div><div className="gantt" style={{ minWidth: `${Math.max(480, maxTime * 42)}px` }}>{gantt.map((segment, index) => <div className={`gantt-segment${segment.pid === snapshot.running ? " running" : ""}`} key={`${segment.pid}-${segment.start}-${index}`} style={{ left: `${segment.start / maxTime * 100}%`, width: `${(segment.end - segment.start) / maxTime * 100}%` }}><span>{segment.pid}</span><small>{segment.start}-{segment.end}</small></div>)}</div></div>
    {mlfq && snapshot.queue_contents ? <div className="queue-grid">{snapshot.queue_contents.map((queue, index) => <div className={`queue-level${snapshot.level_change?.to_level === index ? " changed" : ""}`} key={index}><span>QUEUE {index}</span><div>{queue.length ? queue.map((pid) => <b key={pid}>{pid}</b>) : <em>empty</em>}</div></div>)}</div> : <div className="viz-section"><div className="viz-label">READY QUEUE</div><div className="token-row">{snapshot.ready_queue.length ? snapshot.ready_queue.map((pid) => <b key={pid}>{pid}</b>) : <em>empty</em>}</div></div>}
    <div className="process-grid">{Object.entries(snapshot.process_states).map(([pid, state]) => <div className={`process-card state-${state.toLowerCase()}`} key={pid}><strong>{pid}</strong><span>{state}</span><small>remaining {snapshot.remaining[pid]}</small>{snapshot.queue_levels?.[pid] != null && <small>queue {snapshot.queue_levels[pid]}</small>}</div>)}</div>
  </div>;
}
