from algo_observatory.engines.routing.distance_vector import distance_vector
from algo_observatory.examples import DV_TRIANGLE
from algo_observatory.schemas.routing import RoutingEventKind


def _cost(tables, node, dest) -> float | None:
    row = tables[node]
    entry = next(e for e in row if e.dest == dest)
    return entry.cost


def test_distance_vector_triangle_converges_via_neighbor():
    run = distance_vector(DV_TRIANGLE)
    assert run.summary.converged is True
    tables = run.summary.tables
    assert tables is not None
    assert _cost(tables, "A", "C") == 5.0
    assert _cost(tables, "C", "A") == 5.0
    assert _cost(tables, "A", "B") == 2.0
    hop_ac = next(e for e in tables["A"] if e.dest == "C")
    assert hop_ac.next_hop == "B"


def test_distance_vector_round_records_updates():
    run = distance_vector(DV_TRIANGLE)
    rounds = [s for s in run.snapshots if s.event_kind == RoutingEventKind.ROUND]
    assert rounds
    first = rounds[0]
    assert first.updates
    dests = {(u["node"], u["dest"], u["new_cost"]) for u in first.updates}
    assert ("A", "C", 5.0) in dests
    old_ac = next(u for u in first.updates if u["node"] == "A" and u["dest"] == "C")
    assert old_ac["old_cost"] == 10.0
    assert old_ac["neighbor"] == "B"

    converged = [s for s in run.snapshots if s.event_kind == RoutingEventKind.CONVERGED]
    assert converged
    assert converged[0].converged is True
