"use client";

import { ChevronsLeft, ChevronsRight, Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { useEffect, useState } from "react";

type Props<T> = {
  snapshots: T[];
  index: number;
  onIndexChange: (index: number) => void;
};

export function SnapshotPlayer<T>({ snapshots, index, onIndexChange }: Props<T>) {
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const total = snapshots.length;
  const last = Math.max(total - 1, 0);

  useEffect(() => {
    if (!playing || total < 2) return;
    if (index >= last) { setPlaying(false); return; }
    const timer = window.setInterval(() => {
      onIndexChange(Math.min(index + 1, last));
    }, 900 / speed);
    return () => window.clearInterval(timer);
  }, [index, last, onIndexChange, playing, speed, total]);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target?.matches("input, textarea, select, [contenteditable='true']")) return;
      if (event.key === "ArrowLeft") { event.preventDefault(); onIndexChange(Math.max(index - 1, 0)); }
      if (event.key === "ArrowRight") { event.preventDefault(); onIndexChange(Math.min(index + 1, last)); }
      if (event.key === "Home") { event.preventDefault(); onIndexChange(0); }
      if (event.key === "End") { event.preventDefault(); onIndexChange(last); }
      if (event.key === " ") { event.preventDefault(); setPlaying((current) => !current); }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [index, last, onIndexChange]);

  useEffect(() => { setPlaying(false); }, [snapshots]);

  if (!total) return <div className="player-empty">RUN A SIMULATION TO ENABLE SNAPSHOT PLAYBACK.</div>;
  return <div className="snapshot-player" aria-label="Snapshot player">
    <div className="player-meta"><span>STEP {index + 1} / {total}</span><span>{playing ? "PLAYING" : "PAUSED"}</span></div>
    <input className="scrubber" type="range" min="0" max={last} value={index} onChange={(event) => onIndexChange(Number(event.target.value))} aria-label="Snapshot step" />
    <div className="player-controls">
      <button className="icon-button" title="First snapshot" onClick={() => onIndexChange(0)}><ChevronsLeft size={16} /></button>
      <button className="icon-button" title="Previous snapshot" onClick={() => onIndexChange(Math.max(index - 1, 0))}><SkipBack size={16} /></button>
      <button className="play-button" title={playing ? "Pause" : "Play"} onClick={() => setPlaying((current) => !current)}>{playing ? <Pause size={15} /> : <Play size={15} />}{playing ? "PAUSE" : "PLAY"}</button>
      <button className="icon-button" title="Next snapshot" onClick={() => onIndexChange(Math.min(index + 1, last))}><SkipForward size={16} /></button>
      <button className="icon-button" title="Last snapshot" onClick={() => onIndexChange(last)}><ChevronsRight size={16} /></button>
      <label className="speed-control">SPEED<select value={speed} onChange={(event) => setSpeed(Number(event.target.value))}><option value={0.5}>0.5x</option><option value={1}>1x</option><option value={2}>2x</option><option value={4}>4x</option></select></label>
    </div>
  </div>;
}
