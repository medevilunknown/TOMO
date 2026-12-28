# Plan a pool of idle workers

Use with `harness.optimize`. This is a scheduling exercise. It grants no access to devices.

> Given {{approved devices}} and {{jobs}}, produce a dry-run assignment table with requirements, owner consent, capacity, idle threshold, timeout and fallback. Show what happens when a person returns.

## Example policy

1. List only opted-in workers. Record OS, installed toolchain, free memory, power constraints, isolation and allowed jobs. Exclude machines with unknown permissions.
2. Match required capabilities first. A simulator job needs a compatible simulator. A portable unit test can move to another eligible worker.
3. Give each job a unique ID and one expiring lease. Reserve capacity for the owner. Pause new assignments on activity and drain or checkpoint existing work according to the approved policy.
4. If the worker disappears, invalidate the old lease. Retry an idempotent job once. Accept output only from the current lease. Hold jobs with side effects for review.

| Event | Expected decision |
|---|---|
| Linux idle for 12 minutes, opted in with a 10-minute threshold | Accept one isolated trusted unit test |
| Owner resumes typing | Admit no new work |
| Only Mac with required simulator is busy | Queue the simulator job |
| Unknown pull request requests a personal machine | Decline and use an isolated review environment |
| Provider quota exhausted | Pause and report the limit |

Keep private files and credentials outside the workspace. Use approved service access and budgets. Do not rotate accounts to evade quotas. Compare queue time, completion time, interruptions and energy cost against one machine before expanding.

Inspiration — @aidenjohnston, multi-machine screen recording, approximately 0:38–0:58 and 1:20–1:30. Thresholds are examples. No savings or hardware compatibility verified.
