from __future__ import annotations

import heapq
import math

from algo_observatory.engines.routing.graph import adjacency, finite, merge_multi_edges
from algo_observatory.engines.scheduling.common import EngineError
from algo_observatory.schemas.routing import (
    GraphInput,
    Relaxation,
    RoutingEventKind,
    RoutingRun,
    RoutingSnapshot,
    RoutingSummary,
)


def dijkstra(graph: GraphInput) -> RoutingRun:
    """Dijkstra's algorithm with a snapshot after each extract-min and relaxation."""
    if graph.source is None:
        raise EngineError("source node is required")
    if graph.source not in graph.nodes:
        raise EngineError(f"source {graph.source} is not in the node list")

    adj = merge_multi_edges(adjacency(graph))
    source = graph.source
    dist = {n: math.inf for n in graph.nodes}
    dist[source] = 0.0
    prev: dict[str, str | None] = {n: None for n in graph.nodes}
    visited: list[str] = []
    visited_set: set[str] = set()
    heap: list[tuple[float, str]] = [(0.0, source)]
    snapshots: list[RoutingSnapshot] = []
    step = 0

    def frontier_view() -> list[dict]:
        items: dict[str, float] = {}
        for d, n in heap:
            if n in visited_set:
                continue
            if n not in items or d < items[n]:
                items[n] = d
        return [{"node": n, "distance": finite(d)} for n, d in sorted(items.items(), key=lambda x: (x[1], x[0]))]

    def distances_view() -> dict[str, float | None]:
        return {n: finite(dist[n]) for n in graph.nodes}

    def emit(kind: RoutingEventKind, event: str, **kwargs) -> None:
        nonlocal step
        step += 1
        snapshots.append(
            RoutingSnapshot(
                step=step,
                event_kind=kind,
                event=event,
                distances=distances_view(),
                previous=dict(prev),
                frontier=frontier_view(),
                visited=list(visited),
                **kwargs,
            )
        )

    emit(RoutingEventKind.INIT, f"initialized distances from source {source}", current_node=source)

    while heap:
        d, u = heapq.heappop(heap)
        if u in visited_set:
            continue
        if d > dist[u]:
            continue
        emit(RoutingEventKind.EXTRACT_MIN, f"{u} extracted from frontier", current_node=u)
        visited_set.add(u)
        visited.append(u)
        emit(RoutingEventKind.VISITED, f"{u} marked visited", current_node=u)

        for v, w in sorted(adj[u], key=lambda x: x[0]):
            cand = dist[u] + w
            if cand < dist[v]:
                old = dist[v]
                dist[v] = cand
                prev[v] = u
                heapq.heappush(heap, (cand, v))
                emit(
                    RoutingEventKind.RELAXED,
                    f"edge {u} → {v} relaxed",
                    current_node=u,
                    relaxed_edge=Relaxation(
                        u=u,
                        v=v,
                        old_distance=finite(old),
                        new_distance=cand,
                        via=u,
                    ),
                )

    paths: dict[str, list[str] | None] = {}
    for n in graph.nodes:
        if math.isinf(dist[n]):
            paths[n] = None
            continue
        path: list[str] = []
        cur: str | None = n
        guard = 0
        while cur is not None and guard <= len(graph.nodes):
            path.append(cur)
            cur = prev[cur]
            guard += 1
        path.reverse()
        paths[n] = path if path and path[0] == source else None

    emit(RoutingEventKind.FINISHED, "shortest-path computation complete")
    summary = RoutingSummary(
        algorithm="dijkstra",
        distances=distances_view(),
        paths=paths,
        visited_order=list(visited),
    )
    return RoutingRun(algorithm="dijkstra", snapshots=snapshots, summary=summary)
