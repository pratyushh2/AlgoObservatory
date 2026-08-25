from fastapi.testclient import TestClient

from algo_observatory.api.app import app
from algo_observatory.explain import pipeline

client = TestClient(app, raise_server_exceptions=False)


def request_for(algorithm: str, event_type: str, snapshot: dict):
    return {"algorithm": algorithm, "event_type": event_type, "snapshot": snapshot}


def test_explain_returns_grounded_citation_for_each_algorithm():
    cases = [
        ("round_robin", "quantum_expired", {"step": 1, "time": 4, "running": None, "ready_queue": ["P2", "P1"]}),
        ("mlfq", "demoted", {"step": 1, "time": 2, "running": None, "queue_contents": [["P2"], ["P1"]]}),
        ("priority", "preempted", {"step": 1, "time": 2, "running": None, "ready_queue": ["P1", "P2"]}),
        ("dijkstra", "relaxed", {"step": 1, "current_node": "C", "distances": {"D": 7}}),
        ("distance_vector", "round", {"step": 1, "round": 1, "updates": [{"node": "A", "dest": "C"}]}),
    ]
    for algorithm, event, snapshot in cases:
        response = client.post("/explain", json=request_for(algorithm, event, snapshot))
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["grounded"] is True
        assert body["explanation"]
        assert body["citations"]
        assert 0 <= body["confidence"] <= 1


def test_explain_rejects_unknown_event_combination():
    response = client.post("/explain", json=request_for("dijkstra", "quantum_expired", {}))
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"


def test_fail_closed_does_not_call_generator(monkeypatch):
    pipeline.reset_state()
    called = False

    def forbidden(*_args, **_kwargs):
        nonlocal called
        called = True
        raise AssertionError("generator must not be called")

    monkeypatch.setattr(pipeline, "generate_grounded", forbidden)
    monkeypatch.setattr(pipeline, "retrieve", lambda *_args, **_kwargs: [])
    result = pipeline.explain(pipeline.ExplainRequest(**request_for("round_robin", "quantum_expired", {"step": 1})))
    assert result.grounded is False
    assert called is False
    pipeline.reset_state()


def test_verification_rejects_unsupported_claim():
    assert pipeline.verify_explanation("The process is blue and quantum expired.", [pipeline.Citation(source="x", passage="The process quantum expired.")]) is False
    assert pipeline.verify_explanation("The process quantum expired.", [pipeline.Citation(source="x", passage="The process quantum expired.")]) is True
