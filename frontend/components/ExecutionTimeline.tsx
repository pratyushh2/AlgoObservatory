"use client";

import { CheckCircle2, Circle, Clock3, Cpu, Network } from "lucide-react";

type TimelineSnapshot = { step: number; event: string; event_kind: string; time?: number; round?: number | null };

type Props = { snapshots: TimelineSnapshot[]; index: number; onIndexChange: (index: number) => void; routing?: boolean };

export function ExecutionTimeline({ snapshots, index, onIndexChange, routing = false }: Props) {
  return <section className="timeline-panel panel"><div className="panel-heading">EXECUTION TRACE <span className="trace-count">{snapshots.length} EVENTS</span></div><div className="timeline-list">{snapshots.length ? snapshots.map((snapshot, snapshotIndex) => <button key={`${snapshot.step}-${snapshot.event_kind}`} className={`timeline-item${snapshotIndex === index ? " selected" : ""}`} onClick={() => onIndexChange(snapshotIndex)}><span className="timeline-marker">{snapshotIndex === index ? <CheckCircle2 size={14} /> : <Circle size={14} />}</span><span className="timeline-number">{String(snapshot.step).padStart(2, "0")}</span><span className="timeline-icon">{routing ? <Network size={13} /> : <Cpu size={13} />}</span><span className="timeline-event">{snapshot.event}</span><span className="timeline-time">{snapshot.round != null ? `R${snapshot.round}` : <><Clock3 size={11} /> t={snapshot.time ?? 0}</>}</span></button>) : <p className="timeline-empty">NO EXECUTION EVENTS YET.</p>}</div></section>;
}
