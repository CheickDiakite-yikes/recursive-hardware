# Do the costs survive a firmware change?

Exploratory follow-up, 22 December 2026 UTC. Earlier simulated timings,
price calculations and the four-plan [unequal-count test](../UNEQUAL.md)
are known. That version moved some starting costs by more than the
arithmetic margins near the projected boundaries. We fix the following
check before making these new measurements. Do not revise earlier tables.

Use the exact archived unequal-count RV32I image and both prior Pen
Digits service histories with their original searches. Run every one
of the 26 segments and assemble every one of the 34 allowed schedules.
Start at one resident batch per round. Use these additional batch counts
in gaps 1, 2 and 3, in order.

| Job | Gap 1 | Gap 2 | Gap 3 |
|---|---:|---:|---:|
| Base | 0 | 0 | 0 |
| One | 1 | 1 | 1 |
| Two | 2 | 2 | 2 |
| Earlier work | 103 | 59 | 17 |
| Later work | 13 | 47 | 101 |

The two longer jobs favor opposite ends of the schedule. Their count
vectors together with the one-extra vector have full rank. Each gap
repeats its own resident batch, and the initial round always runs once.
Report every measured tick total, the change from the old short job,
the old rate forecast error after replacing only the base and the
single-round rates measured on this binary. Check every inter-batch
spacing. Save discrepancies even if they contradict the earlier projection.
The multi-round checks can falsify additivity at these inputs. They cannot
prove it for arbitrary counts.

Retain the processor identity, RAM, full copied state, two restored arms,
ordered candidate and prediction checks and command limits of the
[integrated study](../device/PLAN.md). Charge the same 8,193 ticks per
RAM load and check all 260 launches. Keep auditable timestamps and the
information needed to restore full stdout, including all custom operations.
One child at a time, 60 seconds and 30 million ticks per restored arm,
under 1 GB scratch. Mark timeouts, failed checks and missing data as
failures. This is a diagnostic of simulated workloads. Prices, extrapolation
and claims about longer jobs remain separate.
