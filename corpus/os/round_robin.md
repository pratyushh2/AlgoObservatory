# Round Robin

## Quantum expiry
Round Robin places ready processes in a FIFO queue and gives the process at the head a fixed time quantum. If the process is unfinished when its quantum expires, the CPU preempts it and places it at the tail of the ready queue. Processes that arrive at that time are admitted before the preempted process is requeued.

## Dispatch
The scheduler dispatches the process at the head of the ready queue when the CPU is available. A dispatch changes that process from ready to running without changing its remaining burst unless it has executed.

## Completion
A process leaves the ready queue and becomes completed when its remaining burst reaches zero. The scheduler then dispatches the next ready process.
