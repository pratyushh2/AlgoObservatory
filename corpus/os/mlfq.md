# Multi-Level Feedback Queue

## Demotion
In a multi-level feedback queue, queue 0 is the highest-priority queue. A process that consumes a full quantum without completing is demoted to the next lower queue, where it waits behind processes already present.

## Aging promotion
Aging prevents starvation. When a waiting process remains in a lower queue for the configured aging threshold, the scheduler promotes it upward. A boost-to-top policy moves it to queue 0; an up-one policy moves it one level higher.

## Dispatch
The scheduler selects the first available process from the highest-priority non-empty queue. New processes enter queue 0.
