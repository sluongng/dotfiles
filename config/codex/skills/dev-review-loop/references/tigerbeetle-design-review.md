# TigerBeetle design and review patterns

Use the relevant parts for persistent state, concurrency, retries, or work
that can grow with load. TigerBeetle's ledger, replication protocol, storage
engine, client API, and simulator reinforce the same design discipline:
make bad outcomes explicit and make the code's promises checkable. Keep
the target repository's conventions and fault model.

## Make the promise explicit

- Name what must never happen and what must eventually happen, with the
  conditions for progress. “Never apply the same operation twice” and
  “resume accepting work after connectivity returns” are separate claims.
  At a state transition, identify the code that owns the decision and the
  state it changes. Keep local calculations separate from durable updates
  when it makes the transition easier to follow.
- Match checks to trust boundaries. Expected failures such as bad input,
  exhausted capacity, or unreadable storage need an explicit error or recovery
  path. Internal assertions are for impossible states after validation, not
  substitutes for that handling. For a critical persisted invariant, check it
  where data is produced and again where it is consumed; a reader must not
  assume that every byte came from today's writer. Include valid, invalid,
  and boundary cases where they can catch different failures.
- Separate logical order from wall time. If a timeout or callback separates
  the initial check from the write, show how ownership and validity are still
  established on completion. Give units and the scope of any deadline.

## Bound work and make recovery legible

- For changed queues, batches, retries, or scans, name the limiting resource,
  the effective limit, and what happens when it is reached (backpressure,
  rejection, deferral, or another intended outcome). Check the boundary as
  well as the normal case. If batching amortizes a fixed cost, account for
  queueing and latency at low load as well as throughput at saturation.
- When a request can commit but its reply can be lost, trace identity from
  the caller across retries and restarts. Determine when the operation ID is
  saved, how the receiver handles a repeat or a conflicting payload, and
  what evidence resolves an unknown outcome. If safe repetition is not a
  supported guarantee, name the reconciliation step rather than recommending
  a blind retry.
- For persistent-format or rollout changes, check which old/new readers and
  writers may coexist, when the new format or behavior becomes active, and at
  what point rollback ceases to be safe. Separate detection of corrupt state
  from having a verified source to repair it. A checksum alone cannot restore
  missing data.

## Test where the promises can fail

- Start with a repeatable case that exercises the real implementation and
  observes the public outcome. Where hidden state matters, pair it with a
  focused invariant check at the boundary. For example, drop a reply after a
  durable write, repeat the same request, and verify one effect and a defined
  result; separately verify that service makes progress once the fault clears.
- In a partial-failure test, read the resulting state, not just the error.
  TigerBeetle's linked-transfer test checks that a rejected group leaves no
  transfers behind and that a valid transfer in the same commit still applies.
- Where a timing or I/O interleaving is otherwise hard to reproduce, control
  the relevant clock, scheduler, or I/O in the existing harness and retain the
  seed or event sequence. Test fault-free progress and recovery assumptions
  explicitly; a clean simulated schedule neither proves all schedules safe nor
  substitutes for runtime validation on real storage or networks.
- For algorithms with tractable corner cases, cover the small boundary cases
  directly or compare them with a simple reference implementation before
  relying on randomized coverage. Keep additional seeded coverage bounded.

TigerBeetle's startup-only allocation, function-size limit, assertion-density
target, and Zig naming rules are project-specific. Do not copy these as
requirements, forbid recursion by default, or introduce a simulator merely to
satisfy a review. Take the smallest check or design change that addresses the
actual failure mode.

### Source map

- [TigerStyle](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)
  and [paired contracts](https://tigerbeetle.com/blog/2023-12-27-it-takes-two-to-contract)
  for control flow, checked invariants, resource budgets, and naming.
- [Reliable transaction submission](https://docs.tigerbeetle.com/coding/reliable-transaction-submission/),
  [time](https://docs.tigerbeetle.com/coding/time/),
  [performance](https://docs.tigerbeetle.com/concepts/performance/), and
  [upgrades](https://docs.tigerbeetle.com/operating/upgrading/) for client,
  batching, and compatibility boundaries.
- [Storage safety](https://docs.tigerbeetle.com/concepts/safety/) and
  [protocol-aware simulation](https://tigerbeetle.com/blog/2026-08-20-protocol-aware-dst/)
  for intentional faults, recovery, and safety versus liveness.
- Code examples: [production components in the simulator](https://github.com/tigerbeetle/tigerbeetle/blob/306f5822d329e2a5618bb1a0c8e2b2073d1cd2c4/src/testing/cluster.zig#L59-L77),
  [linked-transfer rollback test](https://github.com/tigerbeetle/tigerbeetle/blob/306f5822d329e2a5618bb1a0c8e2b2073d1cd2c4/src/state_machine_tests.zig#L2087-L2108),
  and [bounded binary-search checks](https://github.com/tigerbeetle/tigerbeetle/blob/306f5822d329e2a5618bb1a0c8e2b2073d1cd2c4/src/lsm/binary_search.zig#L561-L569).
