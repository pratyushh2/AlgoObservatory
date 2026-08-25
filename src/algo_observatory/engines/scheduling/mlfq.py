from __future__ import annotations

from collections import deque

from algo_observatory.engines.scheduling.common import (
    EngineError,
    compute_summary,
    make_snapshot,
    validate_processes,
)
from algo_observatory.schemas.scheduling import (
    GanttSegment,
    LevelChange,
    ProcessSpec,
    SchedulingEventKind,
    SchedulingRun,
)


def mlfq(
    processes: list[ProcessSpec],
    quantums: list[int],
    aging_threshold: int | None = None,
    boost_rule: str = "to_top",
) -> SchedulingRun:
    """Multi-Level Feedback Queue.

    Queue 0 is highest priority. New processes enter queue 0.
    Using a full quantum without completing demotes one level (unless already lowest).
    The lowest queue still uses RR with its configured quantum (use a large value for FCFS-like behavior).
    Aging (optional): a waiting process whose wait time reaches `aging_threshold`
    is boosted (`to_top` → queue 0, `up_one` → one level higher).
    """
    validate_processes(processes)
    if not quantums:
        raise EngineError("at least one queue level (quantum) is required")
    if any(q <= 0 for q in quantums):
        raise EngineError("each queue quantum must be > 0")
    if boost_rule not in {"to_top", "up_one"}:
        raise EngineError("boost_rule must be 'to_top' or 'up_one'")
    if aging_threshold is not None and aging_threshold <= 0:
        raise EngineError("aging_threshold must be > 0 when provided")

    n_levels = len(quantums)
    remaining = {p.pid: p.burst_time for p in processes}
    queues: list[deque[str]] = [deque() for _ in range(n_levels)]
    level: dict[str, int] = {}
    wait: dict[str, int] = {p.pid: 0 for p in processes}
    arrived: set[str] = set()
    completed: set[str] = set()
    completion_times: dict[str, int] = {}
    snapshots = []
    gantt: list[GanttSegment] = []
    t = 0
    step = 0
    context_switches = 0
    prev_dispatched: str | None = None

    def ready_flat() -> list[str]:
        out: list[str] = []
        for q in queues:
            out.extend(q)
        return out

    def contents() -> list[list[str]]:
        return [list(q) for q in queues]

    def emit(
        kind: SchedulingEventKind,
        event: str,
        running: str | None,
        level_change: LevelChange | None = None,
        quantum_used: int | None = None,
    ) -> None:
        nonlocal step
        step += 1
        snapshots.append(
            make_snapshot(
                step=step,
                time=t,
                event_kind=kind,
                event=event,
                processes=processes,
                remaining=remaining,
                ready=ready_flat(),
                running=running,
                queue_levels=dict(level),
                queue_contents=contents(),
                level_change=level_change,
                quantum_used=quantum_used,
            )
        )

    def enqueue_arrivals() -> None:
        newcomers = [p for p in processes if p.arrival_time == t and p.pid not in arrived]
        newcomers.sort(key=lambda p: p.pid)
        for p in newcomers:
            arrived.add(p.pid)
            queues[0].append(p.pid)
            level[p.pid] = 0
            wait[p.pid] = 0
            emit(SchedulingEventKind.ARRIVED, f"{p.pid} arrived and entered queue 0", running=None)

    def apply_aging() -> None:
        if aging_threshold is None:
            return
        waiting = [(lvl, pid) for lvl, q in enumerate(queues) for pid in q]
        for _, pid in waiting:
            wait[pid] += 1
        for lvl, pid in waiting:
            if lvl == 0 or wait[pid] < aging_threshold:
                continue
            if pid not in queues[lvl]:
                continue
            queues[lvl].remove(pid)
            new_lvl = 0 if boost_rule == "to_top" else lvl - 1
            queues[new_lvl].append(pid)
            old = level[pid]
            level[pid] = new_lvl
            wait[pid] = 0
            emit(
                SchedulingEventKind.BOOSTED,
                f"{pid} boosted after aging threshold (queue {old} → {new_lvl})",
                running=None,
                level_change=LevelChange(
                    pid=pid, from_level=old, to_level=new_lvl, reason="aging_threshold"
                ),
            )

    def pop_highest() -> tuple[int, str] | None:
        for i, q in enumerate(queues):
            if q:
                return i, q.popleft()
        return None

    emit(SchedulingEventKind.INIT, "simulation initialized", running=None)

    while len(completed) < len(processes):
        enqueue_arrivals()
        picked = pop_highest()
        if picked is None:
            future = [p.arrival_time for p in processes if p.pid not in arrived]
            if not future:
                break
            next_arr = min(future)
            if next_arr > t:
                gap = next_arr - t
                emit(SchedulingEventKind.IDLE, f"CPU idle until t={next_arr}", running=None)
                for _ in range(gap):
                    t += 1
                    apply_aging()
                    enqueue_arrivals()
                continue
            raise RuntimeError("MLFQ ready empty with arrivals at current time")

        lvl, pid = picked
        wait[pid] = 0
        if prev_dispatched is not None and prev_dispatched != pid:
            context_switches += 1
        prev_dispatched = pid
        emit(
            SchedulingEventKind.DISPATCHED,
            f"{pid} dispatched from queue {lvl}",
            running=pid,
        )

        quantum = quantums[lvl]
        slice_start = t
        ran = 0
        while ran < quantum and remaining[pid] > 0:
            t += 1
            remaining[pid] -= 1
            ran += 1
            enqueue_arrivals()
            apply_aging()
            if remaining[pid] == 0:
                break

        gantt.append(GanttSegment(pid=pid, start=slice_start, end=t))

        if remaining[pid] == 0:
            completed.add(pid)
            completion_times[pid] = t
            emit(
                SchedulingEventKind.COMPLETED,
                f"{pid} completed",
                running=None,
                quantum_used=ran,
            )
        elif ran >= quantum and lvl < n_levels - 1:
            new_lvl = lvl + 1
            queues[new_lvl].append(pid)
            level[pid] = new_lvl
            wait[pid] = 0
            emit(
                SchedulingEventKind.DEMOTED,
                f"{pid} demoted after quantum expiry (queue {lvl} → {new_lvl})",
                running=None,
                level_change=LevelChange(
                    pid=pid,
                    from_level=lvl,
                    to_level=new_lvl,
                    reason="quantum_expired",
                ),
                quantum_used=ran,
            )
        else:
            queues[lvl].append(pid)
            wait[pid] = 0
            emit(
                SchedulingEventKind.QUANTUM_EXPIRED,
                f"{pid} quantum expired on lowest queue — requeued at queue {lvl}",
                running=None,
                quantum_used=ran,
            )

    summary = compute_summary(processes, completion_times, context_switches, start_time=0)
    emit(SchedulingEventKind.FINISHED, "run complete", running=None)
    return SchedulingRun(
        algorithm="mlfq",
        snapshots=snapshots,
        summary=summary,
        gantt=gantt,
    )
