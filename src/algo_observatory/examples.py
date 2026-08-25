from dataclasses import asdict

from algo_observatory.schemas.routing import GraphEdge, GraphInput
from algo_observatory.schemas.scheduling import ProcessSpec


def _proc(p: ProcessSpec) -> dict:
    return {
        "pid": p.pid,
        "arrival_time": p.arrival_time,
        "burst_time": p.burst_time,
        "priority": p.priority,
    }


def _graph(g: GraphInput) -> dict:
    return {
        "nodes": list(g.nodes),
        "edges": [asdict(e) for e in g.edges],
        "source": g.source,
    }

# Silberschatz/Galvin: three processes, quantum 4
RR_CLASSIC = {
    "name": "classic_rr_quantum_4",
    "processes": [
        ProcessSpec("P1", 0, 24),
        ProcessSpec("P2", 0, 3),
        ProcessSpec("P3", 0, 3),
    ],
    "time_quantum": 4,
}

RR_STAGGERED = {
    "name": "staggered_arrivals_quantum_2",
    "processes": [
        ProcessSpec("P1", 0, 5),
        ProcessSpec("P2", 1, 3),
        ProcessSpec("P3", 2, 1),
        ProcessSpec("P4", 3, 2),
        ProcessSpec("P5", 4, 3),
    ],
    "time_quantum": 2,
}

PRIORITY_NONPREEMPTIVE = {
    "name": "textbook_priority_non_preemptive",
    "processes": [
        ProcessSpec("P1", 0, 10, 3),
        ProcessSpec("P2", 0, 1, 1),
        ProcessSpec("P3", 0, 2, 4),
        ProcessSpec("P4", 0, 1, 5),
        ProcessSpec("P5", 0, 5, 2),
    ],
}

DIJKSTRA_TEXTBOOK = GraphInput(
    nodes=["A", "B", "C", "D", "E", "F"],
    edges=[
        GraphEdge("A", "B", 4),
        GraphEdge("A", "C", 2),
        GraphEdge("B", "C", 1),
        GraphEdge("B", "D", 5),
        GraphEdge("C", "D", 8),
        GraphEdge("C", "E", 10),
        GraphEdge("D", "E", 2),
        GraphEdge("D", "F", 6),
        GraphEdge("E", "F", 3),
    ],
    source="A",
)

DV_TRIANGLE = GraphInput(
    nodes=["A", "B", "C"],
    edges=[
        GraphEdge("A", "B", 2),
        GraphEdge("B", "C", 3),
        GraphEdge("A", "C", 10),
    ],
)

RR_SINGLE = {
    "name": "single_process",
    "processes": [ProcessSpec("P1", 0, 5)],
    "time_quantum": 2,
}

MLFQ_TWO_LEVEL = {
    "name": "two_level_demotion",
    "processes": [ProcessSpec("P1", 0, 5), ProcessSpec("P2", 0, 3)],
    "quantums": [2, 4],
    "aging_threshold": None,
    "boost_rule": "to_top",
}

MLFQ_AGING = {
    "name": "aging_boost",
    "processes": [ProcessSpec("P1", 0, 8), ProcessSpec("P2", 0, 2)],
    "quantums": [2, 2],
    "aging_threshold": 2,
    "boost_rule": "to_top",
}

PRIORITY_PREEMPTIVE = {
    "name": "preemptive_arrival_interrupt",
    "processes": [
        ProcessSpec("P1", 0, 7, 1),
        ProcessSpec("P2", 2, 4, 2),
        ProcessSpec("P3", 4, 1, 3),
    ],
}

DIJKSTRA_TINY = GraphInput(
    nodes=["S", "A", "B"],
    edges=[GraphEdge("S", "A", 1), GraphEdge("A", "B", 2), GraphEdge("S", "B", 5)],
    source="S",
)

DV_LINE = GraphInput(
    nodes=["A", "B", "C"],
    edges=[GraphEdge("A", "B", 1), GraphEdge("B", "C", 1)],
)


def example_catalog() -> dict[str, list[dict]]:
    """Preset inputs for GET /examples/{algorithm} (2–3 per algorithm)."""
    return {
        "round-robin": [
            {
                "id": RR_CLASSIC["name"],
                "title": "Classic textbook Round Robin (quantum=4)",
                "config": {
                    "processes": [_proc(p) for p in RR_CLASSIC["processes"]],
                    "time_quantum": RR_CLASSIC["time_quantum"],
                },
            },
            {
                "id": RR_STAGGERED["name"],
                "title": "Staggered arrivals (quantum=2)",
                "config": {
                    "processes": [_proc(p) for p in RR_STAGGERED["processes"]],
                    "time_quantum": RR_STAGGERED["time_quantum"],
                },
            },
            {
                "id": RR_SINGLE["name"],
                "title": "Single process",
                "config": {
                    "processes": [_proc(p) for p in RR_SINGLE["processes"]],
                    "time_quantum": RR_SINGLE["time_quantum"],
                },
            },
        ],
        "mlfq": [
            {
                "id": MLFQ_TWO_LEVEL["name"],
                "title": "Two-level MLFQ with demotion",
                "config": {
                    "processes": [_proc(p) for p in MLFQ_TWO_LEVEL["processes"]],
                    "quantums": MLFQ_TWO_LEVEL["quantums"],
                    "aging_threshold": MLFQ_TWO_LEVEL["aging_threshold"],
                    "boost_rule": MLFQ_TWO_LEVEL["boost_rule"],
                },
            },
            {
                "id": MLFQ_AGING["name"],
                "title": "MLFQ with aging boost",
                "config": {
                    "processes": [_proc(p) for p in MLFQ_AGING["processes"]],
                    "quantums": MLFQ_AGING["quantums"],
                    "aging_threshold": MLFQ_AGING["aging_threshold"],
                    "boost_rule": MLFQ_AGING["boost_rule"],
                },
            },
        ],
        "priority": [
            {
                "id": PRIORITY_NONPREEMPTIVE["name"],
                "title": "Non-preemptive priority (textbook)",
                "config": {
                    "processes": [_proc(p) for p in PRIORITY_NONPREEMPTIVE["processes"]],
                    "preemptive": False,
                },
            },
            {
                "id": PRIORITY_PREEMPTIVE["name"],
                "title": "Preemptive priority with arrivals",
                "config": {
                    "processes": [_proc(p) for p in PRIORITY_PREEMPTIVE["processes"]],
                    "preemptive": True,
                },
            },
        ],
        "dijkstra": [
            {
                "id": "textbook_undirected",
                "title": "Textbook undirected weighted graph",
                "config": _graph(DIJKSTRA_TEXTBOOK),
            },
            {
                "id": "tiny_source_s",
                "title": "Tiny three-node graph",
                "config": _graph(DIJKSTRA_TINY),
            },
        ],
        "distance-vector": [
            {
                "id": "triangle",
                "title": "Triangle with a suboptimal direct edge",
                "config": _graph(DV_TRIANGLE),
            },
            {
                "id": "line",
                "title": "Three-node line",
                "config": _graph(DV_LINE),
            },
        ],
    }
