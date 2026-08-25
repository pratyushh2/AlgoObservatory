from __future__ import annotations

import math
from algo_observatory.engines.scheduling.common import EngineError
from algo_observatory.schemas.routing import GraphInput


def adjacency(graph: GraphInput) -> dict[str, list[tuple[str, float]]]:
    nodes = list(graph.nodes)
    if len(nodes) != len(set(nodes)):
        raise EngineError("duplicate node IDs")
    if not nodes:
        raise EngineError("at least one node is required")
    node_set = set(nodes)
    adj: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
    seen_edges: set[tuple[str, str, float]] = set()
    for e in graph.edges:
        if e.source not in node_set or e.target not in node_set:
            raise EngineError(f"edge {e.source}->{e.target} references unknown node")
        if e.weight < 0:
            raise EngineError("negative edge weights are not supported")
        key = (e.source, e.target, e.weight)
        if key in seen_edges:
            continue
        seen_edges.add(key)
        adj[e.source].append((e.target, e.weight))
        if not e.directed and e.source != e.target:
            adj[e.target].append((e.source, e.weight))
    return adj


def finite(x: float) -> float | None:
    if math.isinf(x):
        return None
    return x


def merge_multi_edges(adj: dict[str, list[tuple[str, float]]]) -> dict[str, list[tuple[str, float]]]:
    """Keep the minimum weight if multiple edges exist between a pair."""
    out: dict[str, list[tuple[str, float]]] = {}
    for u, nbrs in adj.items():
        best: dict[str, float] = {}
        for v, w in nbrs:
            best[v] = w if v not in best else min(best[v], w)
        out[u] = list(best.items())
    return out
