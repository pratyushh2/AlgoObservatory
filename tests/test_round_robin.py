from algo_observatory.engines.scheduling.common import EngineError
from algo_observatory.engines.scheduling.round_robin import round_robin
from algo_observatory.examples import RR_CLASSIC, RR_STAGGERED
from algo_observatory.schemas.scheduling import ProcessSpec, SchedulingEventKind


def _by_kind(run, kind):
    return [s for s in run.snapshots if s.event_kind == kind]


def test_rr_rejects_bad_input():
    try:
        round_robin([], 4)
        assert False, "expected error"
    except EngineError:
        pass
    try:
        round_robin([ProcessSpec("P1", 0, 5)], 0)
        assert False
    except EngineError:
        pass
    try:
        round_robin([ProcessSpec("P1", 0, 5), ProcessSpec("P1", 1, 2)], 2)
        assert False
    except EngineError:
        pass


def test_classic_rr_final_metrics():
    run = round_robin(RR_CLASSIC["processes"], RR_CLASSIC["time_quantum"])
    s = run.summary
    assert s.completion_times == {"P1": 30, "P2": 7, "P3": 10}
    assert s.waiting_times == {"P1": 6, "P2": 4, "P3": 7}
    assert abs(s.average_waiting_time - 17 / 3) < 1e-9
    assert abs(s.average_turnaround_time - (30 + 7 + 10) / 3) < 1e-9
    assert abs(s.cpu_utilization - 1.0) < 1e-9


def test_classic_rr_intermediate_quantum_expiry():
    run = round_robin(RR_CLASSIC["processes"], RR_CLASSIC["time_quantum"])
    first_q = _by_kind(run, SchedulingEventKind.QUANTUM_EXPIRED)[0]
    assert first_q.time == 4
    assert "P1" in first_q.event
    assert first_q.remaining["P1"] == 20
    assert first_q.running is None
    assert first_q.ready_queue == ["P2", "P3", "P1"]
    assert first_q.process_states["P1"] == "READY"

    p2_done = next(s for s in _by_kind(run, SchedulingEventKind.COMPLETED) if "P2" in s.event)
    assert p2_done.time == 7
    assert p2_done.remaining["P2"] == 0
    assert p2_done.process_states["P2"] == "COMPLETED"


def test_staggered_rr_arrivals_and_preempt_order():
    run = round_robin(RR_STAGGERED["processes"], RR_STAGGERED["time_quantum"])
    assert run.summary.completion_times == {
        "P1": 13,
        "P2": 12,
        "P3": 5,
        "P4": 9,
        "P5": 14,
    }
    assert run.summary.waiting_times == {
        "P1": 8,
        "P2": 8,
        "P3": 2,
        "P4": 4,
        "P5": 7,
    }
    assert abs(run.summary.average_waiting_time - 5.8) < 1e-9

    first_q = _by_kind(run, SchedulingEventKind.QUANTUM_EXPIRED)[0]
    assert first_q.time == 2
    # P2 and P3 arrived during P1's slice, then P1 is requeued last
    assert first_q.ready_queue == ["P2", "P3", "P1"]


def test_rr_gantt_covers_busy_time():
    run = round_robin(RR_CLASSIC["processes"], 4)
    busy = sum(seg.end - seg.start for seg in run.gantt)
    assert busy == 24 + 3 + 3
