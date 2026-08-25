from __future__ import annotations

import copy
import math

from algo_observatory.engines.routing.graph import adjacency, finite, merge_multi_edges
from algo_observatory.schemas.routing import (
    DistanceVectorTableEntry,
    GraphInput,
    RoutingEventKind,
    RoutingRun,
    RoutingSnapshot,
    RoutingSummary,
)


def _entries(table_row: dict[str, tuple[float, str | None]], nodes: list[str]) -> list[DistanceVectorTableEntry]:
    return [
        DistanceVectorTableEntry(dest=d, cost=finite(table_row[d][0]), next_hop=table_row[d][1])
        for d in nodes
    ]


def _tables_view(
    tables: dict[str, dict[str, tuple[float, str | None]]],
    nodes: list[str],
) -> dict[str, list[DistanceVectorTableEntry]]:
    return {n: _entries(tables[n], nodes) for n in nodes}


def distance_vector(graph: GraphInput, max_rounds: int = 32) -> RoutingRun:
    """Synchronous distance-vector (Bellman-Ford style neighbor exchange).

    Round 0 is the local view (self + direct neighbors). Each later round every
    node simultaneously relaxes destinations through each neighbor's previous
    table. Stops when a round produces no updates, or at max_rounds.
    """
    adj = merge_multi_edges(adjacency(graph))
    nodes = list(graph.nodes)
    snapshots: list[RoutingSnapshot] = []
    step = 0

    tables: dict[str, dict[str, tuple[float, str | None]]] = {}
    for u in nodes:
        row: dict[str, tuple[float, str | None]] = {d: (math.inf, None) for d in nodes}
        row[u] = (0.0, u)
        for v, w in adj[u]:
            if w < row[v][0]:
                row[v] = (w, v)
        tables[u] = row

    def emit(kind: RoutingEventKind, event: str, round_no: int, updates: list[dict], converged: bool | None = None) -> None:
        nonlocal step
        step += 1
        snapshots.append(
            RoutingSnapshot(
                step=step,
                event_kind=kind,
                event=event,
                round=round_no,
                tables=_tables_view(tables, nodes),
                updates=list(updates),
                converged=converged,
            )
        )

    emit(RoutingEventKind.INIT, "initialized local distance vectors", 0, [])

    converged = False
    rounds_run = 0
    for r in range(1, max_rounds + 1):
        rounds_run = r
        new_tables = copy.deepcopy(tables)
        updates: list[dict] = []
        for u in nodes:
            for v, w_uv in adj[u]:
                for dest in nodes:
                    via_cost = tables[v][dest][0]
                    if math.isinf(via_cost):
                        continue
                    cand = w_uv + via_cost
                    old = new_tables[u][dest][0]
                    if cand < old - 1e-12:
                        updates.append(
                            {
                                "node": u,
                                "neighbor": v,
                                "dest": dest,
                                "old_cost": finite(old),
                                "new_cost": cand,
                                "next_hop": v,
                            }
                        )
                        new_tables[u][dest] = (cand, v)
        tables = new_tables
        if not updates:
            converged = True
            emit(
                RoutingEventKind.CONVERGED,
                f"round {r}: no updates — converged",
                r,
                [],
                True,
            )
            break
        emit(
            RoutingEventKind.ROUND,
            f"round {r}: {len(updates)} routing-table update(s)",
            r,
            updates,
            False,
        )
    else:
        emit(
            RoutingEventKind.FINISHED,
            f"stopped after {max_rounds} rounds without full convergence",
            rounds_run,
            [],
            False,
        )

    if converged:
        emit(RoutingEventKind.FINISHED, "distance vector computation complete", rounds_run, [], True)

    summary = RoutingSummary(
        algorithm="distance_vector",
        tables=_tables_view(tables, nodes),
        rounds=rounds_run,
        converged=converged,
        distances=None,
        paths=None,
        visited_order=None,
    )
    return RoutingRun(algorithm="distance_vector", snapshots=snapshots, summary=summary)
