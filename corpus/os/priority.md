# Priority Scheduling

## Preemption
Preemptive priority scheduling compares a newly ready process with the running process. If the newcomer has higher priority, the running process is preempted and returned to the ready queue so the higher-priority process can run.

## Dispatch
The scheduler selects the ready process with the highest numeric priority. Ties are resolved by earlier arrival and then process identifier.

## Completion
When the running process reaches zero remaining burst, it is completed and the scheduler selects the best available ready process.
