from fastapi.testclient import TestClient

from algo_observatory.api.app import app
from algo_observatory.examples import example_catalog

client = TestClient(app, raise_server_exceptions=False)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_examples_round_robin():
    r = client.get("/examples/round-robin")
    assert r.status_code == 200
    body = r.json()
    assert len(body["examples"]) >= 2
    assert "config" in body["examples"][0]


def test_examples_unknown_algorithm():
    r = client.get("/examples/bogus")
    assert r.status_code == 404


def test_round_robin_http_round_trip():
    cfg = example_catalog()["round-robin"][0]["config"]
    r = client.post("/simulate/scheduling/round-robin", json=cfg)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["algorithm"] == "round_robin"
    assert data["summary"]["completion_times"]["P1"] == 30
    assert data["snapshots"][0]["event_kind"] == "init"
    assert any(s["event_kind"] == "quantum_expired" for s in data["snapshots"])


def test_rejects_negative_burst_structured_error():
    r = client.post(
        "/simulate/scheduling/round-robin",
        json={
            "time_quantum": 4,
            "processes": [{"pid": "P1", "arrival_time": 0, "burst_time": -1}],
        },
    )
    assert r.status_code == 422
    body = r.json()
    assert body["error"] == "validation_error"
    assert "details" in body
    assert "traceback" not in body
    assert "Traceback" not in r.text


def test_rejects_duplicate_pids():
    r = client.post(
        "/simulate/scheduling/round-robin",
        json={
            "time_quantum": 2,
            "processes": [
                {"pid": "P1", "arrival_time": 0, "burst_time": 3},
                {"pid": "P1", "arrival_time": 1, "burst_time": 3},
            ],
        },
    )
    assert r.status_code == 422
    assert r.json()["error"] == "validation_error"


def test_mlfq_and_priority_endpoints():
    mlfq_cfg = example_catalog()["mlfq"][0]["config"]
    r = client.post("/simulate/scheduling/mlfq", json=mlfq_cfg)
    assert r.status_code == 200, r.text
    assert r.json()["algorithm"] == "mlfq"

    pri = example_catalog()["priority"][0]["config"]
    r = client.post("/simulate/scheduling/priority", json=pri)
    assert r.status_code == 200, r.text
    assert "priority" in r.json()["algorithm"]


def test_dijkstra_http_round_trip():
    cfg = example_catalog()["dijkstra"][0]["config"]
    r = client.post("/simulate/routing/dijkstra", json=cfg)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["summary"]["distances"]["F"] == 13.0
    assert any(s["event_kind"] == "relaxed" for s in data["snapshots"])


def test_dijkstra_unknown_source():
    r = client.post(
        "/simulate/routing/dijkstra",
        json={"nodes": ["A", "B"], "edges": [{"source": "A", "target": "B", "weight": 1}], "source": "Z"},
    )
    assert r.status_code == 422
    assert r.json()["error"] == "validation_error"


def test_dijkstra_duplicate_nodes():
    r = client.post(
        "/simulate/routing/dijkstra",
        json={"nodes": ["A", "A"], "edges": [], "source": "A"},
    )
    assert r.status_code == 422


def test_dijkstra_normalizes_node_and_edge_ids():
    r = client.post(
        "/simulate/routing/dijkstra",
        json={
            "nodes": [" A ", "B"],
            "edges": [{"source": " A ", "target": "B", "weight": 1}],
            "source": "A",
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["summary"]["distances"]["B"] == 1.0


def test_dijkstra_rejects_non_finite_edge_weight():
    r = client.post(
        "/simulate/routing/dijkstra",
        json={
            "nodes": ["A", "B"],
            "edges": [{"source": "A", "target": "B", "weight": "NaN"}],
            "source": "A",
        },
    )
    assert r.status_code == 422
    assert r.json()["error"] == "validation_error"


def test_distance_vector_http_round_trip():
    cfg = example_catalog()["distance-vector"][0]["config"]
    r = client.post("/simulate/routing/distance-vector", json=cfg)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["summary"]["converged"] is True
    tables = data["summary"]["tables"]
    ac = next(e for e in tables["A"] if e["dest"] == "C")
    assert ac["cost"] == 5.0
