from __future__ import annotations

from collections import deque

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


def round_robin(processes: list[ProcessSpec], time_quantum: int) -> SchedulingRun:
    """Event-driven Round Robin.

    Policy:
    - Ready queue is FIFO.
    - Arrivals at time t are enqueued before a process whose quantum expires at t
      is placed at the tail (new arrivals go ahead of the preempted process).
    - Same-time arrivals are enqueued in ascending pid order.
    """
    validate_processes(processes, time_quantum=time_quantum)
    remaining = {p.pid: p.burst_time for p in processes}
    ready: deque[str] = deque()
    arrived: set[str] = set()
    completed: set[str] = set()
    completion_times: dict[str, int] = {}
    snapshots = []
    gantt: list[GanttSegment] = []
    t = 0
    step = 0
    context_switches = 0
    prev_dispatched: str | None = None

    def emit(kind: SchedulingEventKind, event: str, running: str | None, quantum_used: int | None = None) -> None:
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
                running=running,
                quantum_used=quantum_used,
            )
        )

    def enqueue_arrivals() -> None:
        newcomers = [
            p for p in processes if p.arrival_time == t and p.pid not in arrived
        ]
        newcomers.sort(key=lambda p: p.pid)
        for p in newcomers:
            arrived.add(p.pid)
            ready.append(p.pid)
            emit(SchedulingEventKind.ARRIVED, f"{p.pid} arrived and added to queue", running=None)

    emit(SchedulingEventKind.INIT, "simulation initialized", running=None)

    while len(completed) < len(processes):
        enqueue_arrivals()

        if not ready:
            future = [p.arrival_time for p in processes if p.pid not in arrived]
            if not future:
                break
            next_arr = min(future)
            if next_arr > t:
                emit(SchedulingEventKind.IDLE, f"CPU idle until t={next_arr}", running=None)
                t = next_arr
                continue
            raise RuntimeError("ready queue empty with arrivals at current time")

        pid = ready.popleft()
        if prev_dispatched is not None and prev_dispatched != pid:
            context_switches += 1
        prev_dispatched = pid
        emit(SchedulingEventKind.DISPATCHED, f"{pid} dispatched", running=pid)

        slice_start = t
        ran = 0
        while ran < time_quantum and remaining[pid] > 0:
            t += 1
            remaining[pid] -= 1
            ran += 1
            enqueue_arrivals()
            if remaining[pid] == 0:
                break

        gantt.append(GanttSegment(pid=pid, start=slice_start, end=t))

        if remaining[pid] == 0:
            completed.add(pid)
            completion_times[pid] = t
            emit(SchedulingEventKind.COMPLETED, f"{pid} completed", running=None, quantum_used=ran)
        else:
            ready.append(pid)
            emit(
                SchedulingEventKind.QUANTUM_EXPIRED,
                f"{pid} preempted — quantum expired",
                running=None,
                quantum_used=ran,
            )

    summary = compute_summary(processes, completion_times, context_switches, start_time=0)
    emit(SchedulingEventKind.FINISHED, "run complete", running=None)
    snapshots[-1].remaining = dict(remaining)
    return SchedulingRun(
        algorithm="round_robin",
        snapshots=snapshots,
        summary=summary,
        gantt=gantt,
    )
