from __future__ import annotations

from algo_observatory.schemas.scheduling import (
    ProcessSpec,
    SchedulingSnapshot,
    SchedulingSummary,
)


class EngineError(ValueError):
    """Invalid simulation input."""


def validate_processes(
    processes: list[ProcessSpec],
    *,
    require_priority: bool = False,
    time_quantum: int | None = None,
) -> None:
    if not processes:
        raise EngineError("at least one process is required")
    seen: set[str] = set()
    for p in processes:
        if not p.pid or not str(p.pid).strip():
            raise EngineError("process pid must be a non-empty string")
        if p.pid in seen:
            raise EngineError(f"duplicate pid: {p.pid}")
        seen.add(p.pid)
        if p.arrival_time < 0:
            raise EngineError(f"{p.pid}: arrival_time must be >= 0")
        if p.burst_time <= 0:
            raise EngineError(f"{p.pid}: burst_time must be > 0")
        if require_priority and p.priority is None:
            raise EngineError(f"{p.pid}: priority is required")
    if time_quantum is not None and time_quantum <= 0:
        raise EngineError("time_quantum must be > 0")


def process_states(
    processes: list[ProcessSpec],
    remaining: dict[str, int],
    ready: list[str],
    running: str | None,
    time: int,
) -> dict[str, str]:
    ready_set = set(ready)
    states: dict[str, str] = {}
    for p in processes:
        if remaining[p.pid] == 0:
            states[p.pid] = "COMPLETED"
        elif running == p.pid:
            states[p.pid] = "RUNNING"
        elif p.pid in ready_set:
            states[p.pid] = "READY"
        elif p.arrival_time > time:
            states[p.pid] = "NOT_ARRIVED"
        else:
            states[p.pid] = "READY"
    return states


def make_snapshot(
    *,
    step: int,
    time: int,
    event_kind,
    event: str,
    processes: list[ProcessSpec],
    remaining: dict[str, int],
    ready: list[str],
    running: str | None,
    queue_levels: dict[str, int] | None = None,
    queue_contents: list[list[str]] | None = None,
    level_change=None,
    quantum_used: int | None = None,
    preemptive: bool | None = None,
) -> SchedulingSnapshot:
    return SchedulingSnapshot(
        step=step,
        time=time,
        event_kind=event_kind,
        event=event,
        running=running,
        ready_queue=list(ready),
        remaining=dict(remaining),
        process_states=process_states(processes, remaining, ready, running, time),
        queue_levels=None if queue_levels is None else dict(queue_levels),
        queue_contents=None if queue_contents is None else [list(q) for q in queue_contents],
        level_change=level_change,
        quantum_used=quantum_used,
        preemptive=preemptive,
    )


def compute_summary(
    processes: list[ProcessSpec],
    completion_times: dict[str, int],
    context_switches: int,
    start_time: int = 0,
) -> SchedulingSummary:
    waiting: dict[str, int] = {}
    turnaround: dict[str, int] = {}
    for p in processes:
        tat = completion_times[p.pid] - p.arrival_time
        wt = tat - p.burst_time
        turnaround[p.pid] = tat
        waiting[p.pid] = wt
    n = len(processes)
    makespan = max(completion_times.values()) if completion_times else 0
    busy = sum(p.burst_time for p in processes)
    elapsed = max(makespan - start_time, 1)
    return SchedulingSummary(
        average_waiting_time=sum(waiting.values()) / n,
        average_turnaround_time=sum(turnaround.values()) / n,
        cpu_utilization=busy / elapsed,
        context_switches=context_switches,
        completion_times=dict(completion_times),
        waiting_times=waiting,
        turnaround_times=turnaround,
        makespan=makespan,
    )
