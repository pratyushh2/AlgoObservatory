from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class SchedulingEventKind(str, Enum):
    INIT = "init"
    ARRIVED = "arrived"
    DISPATCHED = "dispatched"
    QUANTUM_EXPIRED = "quantum_expired"
    COMPLETED = "completed"
    PREEMPTED = "preempted"
    DEMOTED = "demoted"
    BOOSTED = "boosted"
    IDLE = "idle"
    FINISHED = "finished"


@dataclass(frozen=True)
class ProcessSpec:
    pid: str
    arrival_time: int
    burst_time: int
    priority: int | None = None


@dataclass(frozen=True)
class GanttSegment:
    pid: str
    start: int
    end: int


@dataclass(frozen=True)
class LevelChange:
    pid: str
    from_level: int
    to_level: int
    reason: str


@dataclass
class SchedulingSnapshot:
    """Algorithm-agnostic scheduling state after a single event.

    All three CPU engines emit this shape so a visualizer can replay without
    knowing which algorithm produced the array.
    """

    step: int
    time: int
    event_kind: SchedulingEventKind
    event: str
    running: str | None
    ready_queue: list[str]
    remaining: dict[str, int]
    process_states: dict[str, str]
    queue_levels: dict[str, int] | None = None
    queue_contents: list[list[str]] | None = None
    level_change: LevelChange | None = None
    quantum_used: int | None = None
    preemptive: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["event_kind"] = self.event_kind.value
        return data


@dataclass
class SchedulingSummary:
    average_waiting_time: float
    average_turnaround_time: float
    cpu_utilization: float
    context_switches: int
    completion_times: dict[str, int]
    waiting_times: dict[str, int]
    turnaround_times: dict[str, int]
    makespan: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SchedulingRun:
    algorithm: str
    snapshots: list[SchedulingSnapshot]
    summary: SchedulingSummary
    gantt: list[GanttSegment] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "snapshots": [s.to_dict() for s in self.snapshots],
            "summary": self.summary.to_dict(),
            "gantt": [asdict(g) for g in self.gantt],
        }
