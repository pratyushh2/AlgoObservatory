from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class RoutingEventKind(str, Enum):
    INIT = "init"
    EXTRACT_MIN = "extract_min"
    RELAXED = "relaxed"
    VISITED = "visited"
    ROUND = "round"
    CONVERGED = "converged"
    FINISHED = "finished"


@dataclass(frozen=True)
class GraphEdge:
    source: str
    target: str
    weight: float
    directed: bool = False


@dataclass(frozen=True)
class GraphInput:
    nodes: list[str]
    edges: list[GraphEdge]
    source: str | None = None


@dataclass(frozen=True)
class Relaxation:
    u: str
    v: str
    old_distance: float | None
    new_distance: float
    via: str | None = None


@dataclass(frozen=True)
class DistanceVectorTableEntry:
    dest: str
    cost: float | None
    next_hop: str | None


@dataclass
class RoutingSnapshot:
    """Shared routing snapshot schema (Dijkstra + Distance Vector)."""

    step: int
    event_kind: RoutingEventKind
    event: str
    distances: dict[str, float | None] | None = None
    previous: dict[str, str | None] | None = None
    current_node: str | None = None
    frontier: list[dict[str, Any]] | None = None
    visited: list[str] | None = None
    relaxed_edge: Relaxation | None = None
    round: int | None = None
    tables: dict[str, list[DistanceVectorTableEntry]] | None = None
    updates: list[dict[str, Any]] | None = None
    converged: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["event_kind"] = self.event_kind.value
        return data


@dataclass
class RoutingSummary:
    algorithm: str
    distances: dict[str, float | None] | None = None
    paths: dict[str, list[str] | None] | None = None
    visited_order: list[str] | None = None
    rounds: int | None = None
    converged: bool | None = None
    tables: dict[str, list[DistanceVectorTableEntry]] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RoutingRun:
    algorithm: str
    snapshots: list[RoutingSnapshot]
    summary: RoutingSummary
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "snapshots": [s.to_dict() for s in self.snapshots],
            "summary": self.summary.to_dict(),
        }
