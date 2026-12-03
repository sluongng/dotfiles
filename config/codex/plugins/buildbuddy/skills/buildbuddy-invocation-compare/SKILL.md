---
name: buildbuddy-invocation-compare
description: Compare two BuildBuddy invocations to explain cache invalidation, action differences, or non-reproducible outputs.
metadata:
  short-description: Compare two BuildBuddy invocations and pinpoint cache/action differences.
---

# BuildBuddy Invocation Compare

For API selection and the public-v1 versus UI-RPC distinction, use the
[shared API index](../../references/api-reference.md). Load only the matching
request reference for this workflow.

## Overview

Compare the relevant evidence from two invocations to explain why actions are
rebuilt or produce divergent outputs. Start from the action or difference the
user supplied. Use the first shared miss only when investigating misses common
to both runs and no specific action is known.

## Workflow

### 0) Preflight: auth + inputs

- Extract invocation IDs from the URLs.
- Confirm API base URL and API key presence without printing the key.
- Create a temp working directory and cache API responses there.
- Use the request templates in `references/requests.md`.

### 1) Diff canonical flags

- Call `GetInvocation` for both IDs.
- Extract the canonical command line (`structuredCommandLine.commandLineLabel` matching `canonical`).
- Sort flags and diff; highlight any differences in startup or command options.
- If canonical is missing, fall back to the only structured command line and note the limitation.
- Some entries may have `commandLineLabel=null`; filter them out to avoid jq errors.

### 2) Match the cache observations

- Read action-cache (AC) scorecard entries for the supplied action, keeping hits
  as well as misses. For a newly missing action, compare a baseline hit with a
  candidate miss rather than filtering both invocations to misses.
- When no action is known and the question is what both runs miss, use
  `scripts/find_first_shared_ac_miss.py` on AC `READ`/`NOT_FOUND` entries
  sorted by start time. Its earliest shared `{target, mnemonic}` is a starting
  point: that grouping can match different actions, and request time is not
  dependency order.
- Record the status, `target_id`, `action_mnemonic`, and `action_id` from each
  side for the next step.

### 3) Resolve the logical action and any recorded result

- Call `GetExecution` with `inline_execute_response=true` when execution evidence
  is relevant. Match target label, mnemonic, and primary output path or another
  stable action identifier; don't assume two entries with the same label and
  mnemonic are the same action.
- Record each `action_digest`, inline result or result digest when available,
  and whether execution actually ran. A baseline cache hit need not have an
  execution record. Use its recorded cache observation and any result captured
  at the time; a new cache read describes current state, not the earlier run.

### 4) Diff Action and ActionResult

Fetch protos via `bazel run //tools/cas` and compare with `diff -u` or `jq`.

Focus on these common divergence points:

- **Input root tree**: Compare `Action.input_root_digest`; if it differs, fetch both trees and identify differing file paths/digests. If only a few files differ, download and diff them.
- **Command args / outputs**: Compare `Command.arguments`, `Command.output_files`, and `Command.output_directories`. Expect platform or toolchain mismatches to surface here.
- **Env / platform properties**: Compare `Command.environment_variables` and `Action.platform.properties`. Treat differences as evidence of non-strict env or platform drift.
- **Output digests**: Compare `ActionResult.output_files` and
  `output_directories` when available. Before treating a difference as evidence
  of nondeterministic execution, confirm the same logical action, the same
  action digest and digest function, and an actual execution in both runs.
  Check untracked inputs as a competing explanation.
- **Same action digest, different cache result**: Check endpoint, instance,
  effective cache partition, and read/write policy before attributing the
  difference to changed inputs. Eviction or a missing prior upload may require
  separate evidence.

Prefer `bb explain` when input roots differ and compact execution logs are available to pinpoint exact input changes.

### 5) Compact execution logs (optional)

- If `execution_log.binpb.zst` appears in the build tool logs, download both logs and diff with `bb explain`.
- Alternatively, pass invocation IDs directly to `bb explain` when the logs are available in BES.

## Response requirements

- State the first verified divergence for the chosen action and what explains
  it. If you found only a shared miss or a downstream difference, distinguish
  that symptom from the cause and identify the next decisive observation.
- Call out which of the divergence categories applies (inputs, command/outputs, env/platform, output digest).
- When UI behavior matters, inspect `app/compare/compare_actions.tsx` or
  `app/compare/compare_invocations.tsx`.

## Resources

- `references/requests.md` for API + jq templates.
- `scripts/find_first_shared_ac_miss.py` to identify the earliest shared AC miss.
