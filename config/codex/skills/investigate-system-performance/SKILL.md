---
name: investigate-system-performance
description: "Diagnose performance regressions, interpret profiles, review benchmarks, or validate latency, throughput, and resource optimizations with representative measurements."
---

# Investigate System Performance

## Goal

Find the dominant cost, explain its mechanism, make the highest-leverage safe
change, and prove the outcome on a representative workload.

Base the workflow on Abseil's [Performance
Hints](https://abseil.io/fast/hints.html). Read
[`references/abseil-performance-playbook.md`](references/abseil-performance-playbook.md)
when selecting optimization techniques, diagnosing a flat profile, or designing
a microbenchmark.

## Core rules

- Define the performance objective and workload before optimizing.
- Prefer observed evidence over code-shape intuition. Use intuition to form a
  testable hypothesis, not to declare a cause.
- Compare the same release, build mode, configuration, input, and environment.
- Change one meaningful factor at a time when establishing causality.
- Treat a microbenchmark as a fast hypothesis tool, not a production forecast.
- Preserve correctness. Include correctness checks in every benchmark or load
  test when practical.
- Keep performance changes behind an encapsulation boundary when possible.
- Weigh runtime, memory, code size, readability, API stability, portability,
  operability, and maintenance together.
- Separate **measured effect**, **correlation**, **estimate**, **hypothesis**, and
  **remaining uncertainty** in reports.
- Do not claim a win when work merely moves to another resource, phase, process,
  or downstream service.

## Workflow

Match the depth to the request. Interpreting an existing profile or reviewing a
benchmark does not automatically require implementation, a new benchmark suite,
or production experiments. Use the stages below that resolve the question;
collect more evidence when it could change the conclusion.

### 1. Frame the question

Record:

- the user-visible objective: latency, tail latency, throughput, CPU time,
  memory, cost, startup time, build time, or scalability
- the exact workload and input distribution
- the affected scope and suspected regression window
- the target environment, concurrency, cache state, and data size
- correctness, API, complexity, memory, and rollout constraints
- the success threshold or budget

For an elapsed-time claim, name the start and end events that answer the
question: first usable result or successful completion, as applicable. If the
timer omits time the user pays (such as queueing, transfers, or rendering),
report it as a component metric, not observed end-to-end impact. Use the same
boundaries on both sides.

When the task continues a known experiment, locate its revision, runner,
fixtures, and results before building a new probe. Reuse the parts that still
match the question, preserve the original, and add controls for what the earlier
experiment did not cover.

For comparisons, verify whether each candidate has a runnable implementation
and record its readiness. A design document supports hypotheses, not measured
comparative results. If a candidate does not exist or cannot run, distinguish
baseline-only preparation or measurements from a two-sided benchmark; do not
present the missing implementation as merely an input to select. Its absence
does not by itself block independently useful baseline work within the user's
authorized scope, but comparative wins and crossover claims remain unmeasured.

Distinguish setup or cold-path work from per-request or per-item hot-path work.
Treat reusable library code as higher leverage because many callers may pay its
cost.

If diagnosing a regression, first identify the narrowest reproducible baseline
and candidate. Prefer a same-release or otherwise controlled A/B that isolates
the feature or change under test.

### 2. Build a cost model

Estimate before instrumenting deeply:

1. Count expensive operations: bytes moved, allocations, comparisons, cache
   misses, lock acquisitions, syscalls, disk operations, RPCs, retries, or
   serialization steps.
2. Multiply by measured local costs when available; otherwise use explicitly
   labeled rough assumptions.
3. Separate total resource work from critical-path latency. Account for overlap,
   fan-out, queueing, concurrency, and variance.
4. Identify the likely dominant term and a plausible lower bound.

For buffer or memory tradeoffs, distinguish retained memory per live operation,
cumulative allocation, transient growth, native memory, and whole-process RSS.
Bounded per input does not mean smaller memory or a bounded aggregate. Derive
aggregate estimates from actual allocation and cleanup lifetimes, including
fan-out, retries/backoff, and background work. Jobs, connection counts, or RPC
slots are not live-object limits unless admission covers that full lifetime.
Label measured high-water marks, conditional estimates, and source-derived
bounds separately, with their exclusions; lower RSS does not negate increased
per-operation retention.

Calibrate rough operation costs on the actual hardware and environment before
using them for a decision. Do not copy historical latency tables as current
facts.

### 3. Establish a trustworthy baseline

Use the highest-fidelity repeatable workload available. Capture:

- source revision and exact command
- optimized production-equivalent build flags with usable symbols
- machine or worker type, CPU topology, memory, storage, and relevant limits
- inputs, request mix, concurrency, duration, warmup, cache state, and seed
- primary metric plus resource and correctness guardrails
- sample count, distribution or variance, and raw artifact paths

When a fast path depends on cache state, name and verify the state of each
prerequisite separately. For example, local payload chunks do not establish a
fully warm read if the manifest still comes from upstream. Use a focused
preflight (such as a path counter, trace, or asserted backend-call count) to
verify the intended path in each arm and probe; do not transfer a cache label
from a different benchmark. Report partially warm or mixed paths explicitly
and limit conclusions to the path exercised.

Prefer a ladder of increasing fidelity:

1. microbenchmark for iteration speed
2. component or single-task load test
3. end-to-end or cluster test
4. production observation when authorized

If two levels disagree, investigate the benchmark model. Do not average away
the disagreement.

For a data-format change bundled with a library upgrade, compare both formats
on the same library version when possible. Use identical stored bytes for a
reader-only control, and verify the format actually read instead of inferring
it from a setting that governs new writes. For codec-only probes, match the
caller's codec implementation and settings or label the substitution. Separate
codec time and encoded size from measured transfer and end-to-end results.

When a proposed timeout or retry budget lacks a trustworthy production latency
baseline, separate behavior-preserving latency instrumentation from the budget
change. Measure the current distribution before choosing the cap, unless an
established safety requirement calls for an immediate bound. Local timings do
not establish the production budget, and instrumentation does not authorize
deployment or production experiments.

For Bazel build/test comparisons, read
[`references/bazel-build-benchmarks.md`](references/bazel-build-benchmarks.md)
before starting the matrix or diagnosing a regression. It covers cache-phase
pilots, timing boundaries, existing invocation evidence, and failed attempts.
For checkout, lazy-filesystem, or prefetch comparisons using Bazel queries, read
[`references/bazel-query-checkout-benchmarks.md`](references/bazel-query-checkout-benchmarks.md)
for clone-to-query timing, transport fidelity, hydration accounting, and watcher
validation. Query results alone do not validate input-content hashing.

### 4. Profile broad to narrow

Start with whole-program evidence, then add the profile that tests the leading
hypothesis:

- CPU or wall-clock call graph and flame graph
- off-CPU or scheduler time
- allocation count, retained memory, heap growth, or GC
- lock contention and critical-section duration
- I/O, syscall, network, queue, retry, and backpressure data
- cache misses, branch misses, memory bandwidth, instruction footprint, and
  context switches

Use `pprof` for supported runtimes and `perf` for Linux CPU and hardware-counter
detail, but follow the repository's established profiler first. Verify that
symbols, sampling frequency, build mode, and workload make the profile useful.

For a Go profile the user wants to inspect interactively, use
`go tool pprof -no_browser -http=127.0.0.1:PORT` on the original artifact.
Select the sample type that answers the question (for example, `inuse_space`
for retained heap). Verify the view loads and open it in the intended
browser when requested. Keep private profiles off shared report hosts. If
inferring a release from a profile, verify the executable mapping and
symbolized addresses against the candidate binary. A matching build ID can
narrow candidates; it does not by itself establish the release or what is
running now.

For a distributed system, also map time and work across stages, queues, fan-out,
retries, serialization, payload sizes, and remote dependencies. When an
optimization skips or defers work on one path, check whether the work disappears
or moves to a follow-up RPC, another peer, or a background worker. Compare the
relevant resource costs per completed operation at matched load. Abseil's
source page mainly covers a single binary, so do not force a local CPU
explanation onto a distributed latency problem.

When CPU and network transfer are separate objectives, report CPU by component
and bytes by actual route and hop. Compare cache states where they change the
route's cost. Include attributable follow-up reads; a smaller initial response
may only move bytes to a later RPC. State any attribution gaps.
State what each counter measures: method-level compressed payload, physical
traffic per hop, and logical bytes counted for usage are not interchangeable.

When the CPU profile is flat, use the flat-profile playbook in the reference.

### 5. State and rank hypotheses

Write each candidate in this form:

```text
Observation -> suspected mechanism -> proposed change -> predicted metric or
counter movement -> correctness and tradeoff risks -> validation experiment
```

Rank candidates by expected system impact, confidence, implementation cost, and
reversibility. Prefer, roughly:

1. eliminate work or improve the algorithm
2. batch work or change a boundary/API
3. improve representation and locality
4. reduce allocations, copies, parsing, and conversions
5. shorten or remove synchronization and I/O from hot paths
6. specialize common cases, defer, precompute, reuse, or cache
7. reduce code footprint and help the compiler
8. apply low-level SIMD, alignment, prefetch, or lock-free techniques only with
   profile and counter support

### 6. Implement narrowly

Make one coherent change that tests the hypothesis. Preserve unrelated work.
Keep fallbacks and uncommon cases correct. Avoid exposing a new public API or
configuration knob unless the measured benefit cannot be achieved within the
existing abstraction.

Add or retain a benchmark when it represents a stable property worth guarding.
Do not bake machine-specific timing thresholds into ordinary tests unless the
project has a controlled performance-test environment.

### 7. Validate causality and system impact

Run baseline and candidate under matched conditions. Check:

- the primary metric and uncertainty
- the predicted profile or counter movement
- correctness and the required output-equivalence contract
- CPU, memory, allocations, I/O, and code-size guardrails
- multiple data sizes and relevant concurrency levels
- both common and adverse cases
- a higher-fidelity workload than the microbenchmark

For generated-artifact comparisons, distinguish the properties being checked:
functional smoke tests, semantic equivalence, cross-tool byte identity, and
same-tool repeatability. Matched inputs/options and passing smoke tests do not
prove the other properties. When byte identity is requested or material, use
retained sizes to rule it out, or hashes/direct byte comparisons to check it;
report cross-tool equality separately from repeated runs of the same tool.
Different tools may legitimately emit different bytes. State untested properties
without treating byte identity as a universal correctness requirement.

Inspect generated code only for hot routines where the hypothesis depends on
compiler behavior. Re-run enough samples to distinguish the effect from noise,
alignment changes, thermal behavior, frequency scaling, or shared-host load.

If the candidate loses or the mechanism does not move as predicted, revise the
hypothesis or benchmark. Do not rationalize the result after the fact.

When claiming an improvement beyond the inputs used to tune the change, check
at least one relevant workload that did not guide tuning. An existing realistic
fixture is enough if it exercises the claimed path. If none is available, limit
the claim to the measured inputs instead of expanding the benchmark by default.

### 8. Report and operationalize

Report:

| Field | Required content |
| --- | --- |
| Objective | Metric, workload, and success threshold |
| Baseline | Revision, command, environment, sample count, and result |
| Evidence | Profile, trace, counters, or cost model with artifact paths |
| Mechanism | Why the observed cost occurs |
| Change | Narrow implementation and correctness implications |
| Result | Matched A/B effect with variance or confidence |
| Fidelity | Micro, component, end-to-end, or production level reached |
| Tradeoffs | CPU, memory, code size, API, complexity, and portability |
| Confidence | Proven facts, inferences, limitations, and next validation |

State negative results and unchanged metrics. Keep benchmark and profile
artifacts local or untracked unless the user asks to publish them.
