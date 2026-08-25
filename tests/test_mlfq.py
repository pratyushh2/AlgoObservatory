from algo_observatory.engines.scheduling.mlfq import mlfq
from algo_observatory.schemas.scheduling import ProcessSpec, SchedulingEventKind


def test_mlfq_demotion_after_full_quantum():
    processes = [ProcessSpec("P1", 0, 5), ProcessSpec("P2", 0, 3)]
    run = mlfq(processes, quantums=[2, 4], aging_threshold=None)

    demotions = [s for s in run.snapshots if s.event_kind == SchedulingEventKind.DEMOTED]
    assert len(demotions) == 2
    assert demotions[0].level_change is not None
    assert demotions[0].level_change.pid == "P1"
    assert demotions[0].level_change.from_level == 0
    assert demotions[0].level_change.to_level == 1
    assert demotions[0].level_change.reason == "quantum_expired"
    assert demotions[0].time == 2
    assert demotions[0].remaining["P1"] == 3
    assert demotions[0].queue_contents is not None
    assert "P1" in demotions[0].queue_contents[1]

    assert run.summary.completion_times == {"P1": 7, "P2": 8}
    assert run.summary.waiting_times == {"P1": 2, "P2": 5}


def test_mlfq_aging_boosts_starved_process():
    # P1 monopolizes high queue if we did not age; P2 waits in lower queue.
    processes = [ProcessSpec("P1", 0, 8), ProcessSpec("P2", 0, 2)]
    run = mlfq(processes, quantums=[2, 2], aging_threshold=2, boost_rule="to_top")
    boosts = [s for s in run.snapshots if s.event_kind == SchedulingEventKind.BOOSTED]
    assert boosts, "expected at least one aging boost"
    assert boosts[0].level_change is not None
    assert boosts[0].level_change.reason == "aging_threshold"
    assert boosts[0].level_change.to_level == 0


def test_mlfq_lowest_queue_requeues_without_demote():
    processes = [ProcessSpec("P1", 0, 5)]
    run = mlfq(processes, quantums=[2], aging_threshold=None)
    demotions = [s for s in run.snapshots if s.event_kind == SchedulingEventKind.DEMOTED]
    assert demotions == []
    expired = [s for s in run.snapshots if s.event_kind == SchedulingEventKind.QUANTUM_EXPIRED]
    assert expired
    assert expired[0].queue_contents is not None
    assert expired[0].queue_contents[0] == ["P1"]
