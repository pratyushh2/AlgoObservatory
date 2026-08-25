from algo_observatory.engines.scheduling.priority import priority_scheduling
from algo_observatory.examples import PRIORITY_NONPREEMPTIVE
from algo_observatory.schemas.scheduling import ProcessSpec, SchedulingEventKind


def test_non_preemptive_textbook_order():
    run = priority_scheduling(PRIORITY_NONPREEMPTIVE["processes"], preemptive=False)
    assert [seg.pid for seg in run.gantt] == ["P4", "P3", "P1", "P5", "P2"]
    assert run.summary.completion_times == {
        "P4": 1,
        "P3": 3,
        "P1": 13,
        "P5": 18,
        "P2": 19,
    }
    assert run.summary.waiting_times == {
        "P4": 0,
        "P3": 1,
        "P1": 3,
        "P5": 13,
        "P2": 18,
    }
    assert abs(run.summary.average_waiting_time - 7.0) < 1e-9
    preempts = [s for s in run.snapshots if s.event_kind == SchedulingEventKind.PREEMPTED]
    assert preempts == []


def test_preemptive_higher_priority_interrupts():
    processes = [
        ProcessSpec("P1", 0, 7, 1),
        ProcessSpec("P2", 2, 4, 2),
        ProcessSpec("P3", 4, 1, 3),
    ]
    run = priority_scheduling(processes, preemptive=True)
    assert [(seg.pid, seg.start, seg.end) for seg in run.gantt] == [
        ("P1", 0, 2),
        ("P2", 2, 4),
        ("P3", 4, 5),
        ("P2", 5, 7),
        ("P1", 7, 12),
    ]
    assert run.summary.completion_times == {"P1": 12, "P2": 7, "P3": 5}

    first_preempt = [
        s for s in run.snapshots if s.event_kind == SchedulingEventKind.PREEMPTED
    ][0]
    assert first_preempt.time == 2
    assert "P1" in first_preempt.event
    assert first_preempt.ready_queue[-1] == "P1" or "P1" in first_preempt.ready_queue
    assert first_preempt.process_states["P1"] == "READY"
    assert first_preempt.remaining["P1"] == 5
