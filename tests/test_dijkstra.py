from algo_observatory.engines.routing.dijkstra import dijkstra
from algo_observatory.engines.scheduling.common import EngineError
from algo_observatory.examples import DIJKSTRA_TEXTBOOK
from algo_observatory.schemas.routing import GraphEdge, GraphInput, RoutingEventKind


def test_dijkstra_shortest_paths():
    run = dijkstra(DIJKSTRA_TEXTBOOK)
    assert run.summary.distances == {
        "A": 0.0,
        "B": 3.0,
        "C": 2.0,
        "D": 8.0,
        "E": 10.0,
        "F": 13.0,
    }
    assert run.summary.paths["A"] == ["A"]
    assert run.summary.paths["B"] == ["A", "C", "B"]
    assert run.summary.paths["F"] == ["A", "C", "B", "D", "E", "F"]
    assert run.summary.visited_order[0] == "A"


def test_dijkstra_intermediate_relaxation():
    run = dijkstra(DIJKSTRA_TEXTBOOK)
    relaxed = [s for s in run.snapshots if s.event_kind == RoutingEventKind.RELAXED]
    first = relaxed[0]
    assert first.relaxed_edge is not None
    assert first.relaxed_edge.u == "A"
    assert first.relaxed_edge.v == "B"
    assert first.relaxed_edge.old_distance is None
    assert first.relaxed_edge.new_distance == 4.0

    improve_b = next(
        s
        for s in relaxed
        if s.relaxed_edge and s.relaxed_edge.u == "C" and s.relaxed_edge.v == "B"
    )
    assert improve_b.relaxed_edge.old_distance == 4.0
    assert improve_b.relaxed_edge.new_distance == 3.0
    assert improve_b.distances["B"] == 3.0
    assert improve_b.current_node == "C"


def test_dijkstra_rejects_missing_source():
    g = GraphInput(nodes=["A"], edges=[], source=None)
    try:
        dijkstra(g)
        assert False
    except EngineError:
        pass


def test_dijkstra_disconnected_node_stays_infinite():
    g = GraphInput(
        nodes=["A", "B", "Z"],
        edges=[GraphEdge("A", "B", 1)],
        source="A",
    )
    run = dijkstra(g)
    assert run.summary.distances["Z"] is None
    assert run.summary.paths["Z"] is None
