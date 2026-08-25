from __future__ import annotations

import math

from pydantic import BaseModel, Field, field_validator, model_validator


class ProcessIn(BaseModel):
    pid: str = Field(min_length=1)
    arrival_time: int
    burst_time: int
    priority: int | None = None

    @field_validator("pid")
    @classmethod
    def pid_stripped(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("pid must be non-empty")
        return s

    @field_validator("arrival_time")
    @classmethod
    def arrival_nonneg(cls, v: int) -> int:
        if v < 0:
            raise ValueError("arrival_time must be >= 0")
        return v

    @field_validator("burst_time")
    @classmethod
    def burst_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("burst_time must be > 0")
        return v


class RoundRobinIn(BaseModel):
    processes: list[ProcessIn]
    time_quantum: int

    @field_validator("time_quantum")
    @classmethod
    def quantum_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("time_quantum must be > 0")
        return v

    @field_validator("processes")
    @classmethod
    def unique_pids(cls, v: list[ProcessIn]) -> list[ProcessIn]:
        _require_unique_pids(v)
        return v


class MLFQIn(BaseModel):
    processes: list[ProcessIn]
    quantums: list[int]
    aging_threshold: int | None = None
    boost_rule: str = "to_top"

    @field_validator("processes")
    @classmethod
    def unique_pids(cls, v: list[ProcessIn]) -> list[ProcessIn]:
        _require_unique_pids(v)
        return v

    @field_validator("quantums")
    @classmethod
    def quantums_ok(cls, v: list[int]) -> list[int]:
        if not v:
            raise ValueError("quantums must contain at least one level")
        if any(q <= 0 for q in v):
            raise ValueError("each quantum must be > 0")
        return v

    @field_validator("boost_rule")
    @classmethod
    def boost_ok(cls, v: str) -> str:
        if v not in {"to_top", "up_one"}:
            raise ValueError("boost_rule must be 'to_top' or 'up_one'")
        return v

    @field_validator("aging_threshold")
    @classmethod
    def aging_ok(cls, v: int | None) -> int | None:
        if v is not None and v <= 0:
            raise ValueError("aging_threshold must be > 0 when set")
        return v


class PriorityIn(BaseModel):
    processes: list[ProcessIn]
    preemptive: bool = True

    @field_validator("processes")
    @classmethod
    def unique_and_priority(cls, v: list[ProcessIn]) -> list[ProcessIn]:
        _require_unique_pids(v)
        for p in v:
            if p.priority is None:
                raise ValueError(f"{p.pid}: priority is required")
        return v


class EdgeIn(BaseModel):
    source: str
    target: str
    weight: float
    directed: bool = False

    @field_validator("source", "target")
    @classmethod
    def endpoint_stripped(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("edge endpoints must be non-empty")
        return s

    @field_validator("weight")
    @classmethod
    def weight_nonneg(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("edge weight must be finite")
        if v < 0:
            raise ValueError("edge weight must be >= 0")
        return v


class GraphIn(BaseModel):
    nodes: list[str]
    edges: list[EdgeIn]
    source: str | None = None

    @field_validator("nodes")
    @classmethod
    def unique_nodes(cls, v: list[str]) -> list[str]:
        cleaned = [n.strip() for n in v]
        if any(not n for n in cleaned):
            raise ValueError("node IDs must be non-empty")
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("duplicate node IDs")
        if not cleaned:
            raise ValueError("at least one node is required")
        return cleaned

    @model_validator(mode="after")
    def edges_reference_nodes(self) -> GraphIn:
        node_set = set(self.nodes)
        for e in self.edges:
            if e.source not in node_set or e.target not in node_set:
                raise ValueError(f"edge {e.source}->{e.target} references unknown node")
        return self


class DijkstraIn(GraphIn):
    source: str

    @model_validator(mode="after")
    def source_in_nodes(self) -> DijkstraIn:
        if self.source not in self.nodes:
            raise ValueError("source must be one of the graph nodes")
        return self


class DistanceVectorIn(GraphIn):
    max_rounds: int = 32

    @field_validator("max_rounds")
    @classmethod
    def rounds_ok(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("max_rounds must be > 0")
        return v


class ErrorBody(BaseModel):
    error: str
    message: str
    details: list[str] | None = None


def _require_unique_pids(processes: list[ProcessIn]) -> None:
    if not processes:
        raise ValueError("at least one process is required")
    seen: set[str] = set()
    for p in processes:
        if p.pid in seen:
            raise ValueError(f"duplicate pid: {p.pid}")
        seen.add(p.pid)
