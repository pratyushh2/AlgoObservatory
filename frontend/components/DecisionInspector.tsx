import { AlertTriangle, ChevronDown, ChevronRight, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type SimulationRun } from "@/lib/api";

type Snapshot = Record<string, unknown> & { step: number; event: string; event_kind: string };
type Props = { run: SimulationRun | null; index: number };

function entries(snapshot: Snapshot | undefined) {
  if (!snapshot) return [];
  return Object.entries(snapshot).filter(([key]) => !["step", "event", "event_kind"].includes(key));
}

function format(value: unknown) { return typeof value === "object" ? JSON.stringify(value) : String(value ?? "-" ); }

export function DecisionInspector({ run, index }: Props) {
  const [diff, setDiff] = useState(true);
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const [explanation, setExplanation] = useState<Record<string, unknown> | null>(null);
  const [loadingExplanation, setLoadingExplanation] = useState(false);
  const current = run?.snapshots[index] as Snapshot | undefined;
  const previous = run?.snapshots[index - 1] as Snapshot | undefined;
  const changes = entries(current).filter(([key, value]) => format(value) !== format(previous?.[key]));
  useEffect(() => {
    if (!run || !current) { setExplanation(null); return; }
    let active = true;
    setLoadingExplanation(true);
    api.explain({ algorithm: run.algorithm, event_type: current.event_kind, snapshot: current, previous_snapshot: previous ?? null })
      .then((result) => { if (active) setExplanation(result); })
      .catch(() => { if (active) setExplanation({ grounded: false, reason: "The explanation service could not be reached.", retrieved_evidence: [] }); })
      .finally(() => { if (active) setLoadingExplanation(false); });
    return () => { active = false; };
  }, [current, previous, run, index]);
  if (!current) return <aside className="inspector"><p className="eyebrow">DECISION INSPECTOR</p><div className="panel"><div className="panel-body"><p className="inspector-copy">Run an algorithm and select a snapshot to inspect its transition.</p></div></div></aside>;
  const grounded = explanation?.grounded === true;
  const evidence = (explanation?.retrieved_evidence as { source: string; passage: string; similarity: number }[] | undefined) ?? [];
  return <aside className="inspector"><p className="eyebrow">DECISION INSPECTOR</p><div className="inspector-event"><span className="inspector-kicker">CURRENT EVENT</span><strong>{current.event_kind.replaceAll("_", " ").toUpperCase()}</strong><p>{current.event}</p><span className="step-chip">STEP {current.step}</span></div><div className="diff-heading"><span>STATE DIFF</span><button className="text-button" onClick={() => setDiff((value) => !value)}>{diff ? "HIDE" : "SHOW"}</button></div>{diff && <div className="diff-block">{changes.length ? changes.map(([key, value]) => <div className="diff-row" key={key}><span>{key}</span><div><del>{format(previous?.[key])}</del><ins>{format(value)}</ins></div></div>) : <p className="inspector-copy">No fields changed from the previous snapshot.</p>}</div>}<div className="why-block"><span className="inspector-kicker">WHY DID THIS HAPPEN?</span>{loadingExplanation ? <p className="inspector-copy">RETRIEVING EVIDENCE...</p> : grounded ? <><p className="grounded-explanation">{String(explanation.explanation)}</p><p className="confidence">SUPPORTED / {Number(explanation.confidence).toFixed(2)}</p></> : <p className="inspector-copy">{String(explanation?.reason ?? "Explanation unavailable.")}</p>}</div><div className={`grounding${grounded ? " supported" : ""}`}><div><ShieldCheck size={15} /><span>GROUNDING STATUS</span></div><strong>{grounded ? "SUPPORTED" : "EXPLANATION NOT GROUNDED"}</strong>{grounded ? <>{(explanation.citations as { source: string; passage: string }[]).map((citation) => <p className="citation" key={citation.source}><b>{citation.source}</b><br />{citation.passage}</p>)}</> : <p>No sufficiently relevant source passage was found. The system will not generate an unsupported explanation.</p>}<button className="text-button" onClick={() => setEvidenceOpen((value) => !value)}>{evidenceOpen ? <ChevronDown size={13} /> : <ChevronRight size={13} />} VIEW RETRIEVED EVIDENCE</button>{evidenceOpen && <div>{evidence.length ? evidence.map((item) => <p className="citation" key={item.source}><b>{item.source} / {item.similarity.toFixed(2)}</b><br />{item.passage}</p>) : <p className="evidence-empty"><AlertTriangle size={13} /> No retrieved passages.</p>}</div>}</div></aside>;
}
