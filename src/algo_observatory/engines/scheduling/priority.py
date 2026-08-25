from __future__ import annotations

from algo_observatory.engines.scheduling.common import (
    compute_summary,
    make_snapshot,
    validate_processes,
)
from algo_observatory.schemas.scheduling import (
    GanttSegment,
    ProcessSpec,
    SchedulingEventKind,
    SchedulingRun,
)


def _select(ready: list[str], processes: list[ProcessSpec]) -> str:
    """Higher numeric priority wins. Ties: earlier arrival, then pid."""
    meta = {p.pid: p for p in processes}

    def key(pid: str) -> tuple:
        p = meta[pid]
        return (-(p.priority or 0), p.arrival_time, pid)

    return min(ready, key=key)


def priority_scheduling(
    processes: list[ProcessSpec],
    preemptive: bool = True,
) -> SchedulingRun:
    """Priority scheduling.

    Higher integer `priority` is more important (textbook convention).
    Preemptive: a newly arrived higher-priority process interrupts the CPU.
    Non-preemptive: the running process runs to completion.
    """
    validate_processes(processes, require_priority=True)
    remaining = {p.pid: p.burst_time for p in processes}
    ready: list[str] = []
    arrived: set[str] = set()
    completed: set[str] = set()
    completion_times: dict[str, int] = {}
    snapshots = []
    gantt: list[GanttSegment] = []
    t = 0
    step = 0
    context_switches = 0
    prev_dispatched: str | None = None
    running: str | None = None
    segment_start: int | None = None

    def emit(kind: SchedulingEventKind, event: str, current: str | None) -> None:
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
                ready=list(ready),
                running=current,
                preemptive=preemptive,
            )
        )

    def enqueue_arrivals(current_running: str | None) -> list[str]:
        newcomers = [p for p in processes if p.arrival_time == t and p.pid not in arrived]
        newcomers.sort(key=lambda p: p.pid)
        arrived_now: list[str] = []
        for p in newcomers:
            arrived.add(p.pid)
            ready.append(p.pid)
            arrived_now.append(p.pid)
            emit(SchedulingEventKind.ARRIVED, f"{p.pid} arrived and added to queue", current_running)
        return arrived_now

    def close_segment() -> None:
        nonlocal segment_start
        if running is not None and segment_start is not None and t > segment_start:
            gantt.append(GanttSegment(pid=running, start=segment_start, end=t))
        segment_start = None

    emit(SchedulingEventKind.INIT, "simulation initialized", None)

    while len(completed) < len(processes):
        enqueue_arrivals(running)

        if running is None:
            if not ready:
                future = [p.arrival_time for p in processes if p.pid not in arrived]
                if not future:
                    break
                next_arr = min(future)
                if next_arr > t:
                    emit(SchedulingEventKind.IDLE, f"CPU idle until t={next_arr}", None)
                    t = next_arr
                    continue
                raise RuntimeError("priority ready empty with arrivals at current time")
            pid = _select(ready, processes)
            ready.remove(pid)
            running = pid
            if prev_dispatched is not None and prev_dispatched != pid:
                context_switches += 1
            prev_dispatched = pid
            segment_start = t
            emit(SchedulingEventKind.DISPATCHED, f"{pid} dispatched", running)
            continue

        # Run exactly one time unit, then re-evaluate (preemption / completion).
        t += 1
        remaining[running] -= 1
        newcomers = enqueue_arrivals(running)

        if remaining[running] == 0:
            completed.add(running)
            completion_times[running] = t
            done = running
            close_segment()
            running = None
            emit(SchedulingEventKind.COMPLETED, f"{done} completed", None)
            continue

        if preemptive and newcomers:
            challenger = _select(ready + [running], processes)
            if challenger != running:
                close_segment()
                ready.append(running)
                preempted = running
                running = None
                emit(
                    SchedulingEventKind.PREEMPTED,
                    f"{preempted} preempted — higher priority process ready",
                    None,
                )

    if running is not None:
        close_segment()

    summary = compute_summary(processes, completion_times, context_switches, start_time=0)
    emit(SchedulingEventKind.FINISHED, "run complete", None)
    return SchedulingRun(
        algorithm="priority_preemptive" if preemptive else "priority_non_preemptive",
        snapshots=snapshots,
        summary=summary,
        gantt=gantt,
    )
