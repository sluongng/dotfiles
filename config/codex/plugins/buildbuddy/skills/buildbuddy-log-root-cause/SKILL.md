---
name: buildbuddy-log-root-cause
description: Diagnose BuildBuddy or bb CLI logs and reported symptoms when no specific invocation is available.
---

# BuildBuddy Log Root Cause

Use this for BuildBuddy reports that start from pasted logs, screenshots, vague
customer symptoms, or source-backed questions instead of a single invocation URL.
If the request is clearly internal, admin, or needs sensitive local data, prefer
the local-only BuildBuddy Dev plugin.

## Workflow

1. Normalize the symptom:
   - exact log lines and timestamps
   - Bazel, `bb` CLI, sidecar, executor, cache proxy, UI, or server component
   - whether an invocation URL, group, host, or executor id is available

2. Route when a focused skill fits:
   - invocation URL or target failure: `$buildbuddy-invocation-troubleshoot`
   - two invocations or cache invalidation comparison: `$buildbuddy-invocation-compare`
   - one action replay: `$buildbuddy-action-reproduce`
   - flaky target ranking: `$buildbuddy-flaky-tests`

3. If no focused skill fits, inspect source and logs directly:
   - Prefer `rg` in the local BuildBuddy checkout, usually
     `${BUILDBUDDY_CHECKOUT:-$HOME/work/buildbuddy-io/buildbuddy}`, when it is
     available.
   - Trace frontend gates and backend authorization separately for UI access
     questions.
   - Trace Bazel client, sidecar, BuildBuddy server, executor, and proxy layers
     separately before merging symptoms into one root cause.
   - For a source-backed support packet with missing runtime evidence, use
     `$ask-buddy` and its bounded support-preparation workflow.

## Known Diagnostic Shapes

- FastCDC warning with `bb`: check whether sidecar `GetCapabilities` failed its
  upstream call and returned default capabilities before blaming server support.
- BES upload failure: analyze `publishBuildEvents`, proxy stream `Recv`, ACKs,
  retries, and `bes_upload_mode` separately from cache capability warnings.
- Invocation id mismatch: distinguish request id, REAPI
  `RequestMetadata.tool_invocation_id`, and the BES stream invocation id.
- Executor page or role access: trace the frontend route gate and backend
  `allowed_rpc` or capability checks rather than inferring from role names.
- Cache proxy behavior: trace `FindMissing`, `BatchUpdateBlobs`, bytestream
  writes, remote downloader paths, and request metadata forwarding explicitly.
- Missing CAS blob: when a digest is available and a read is authorized, check
  current availability early with `bb download` or `ByteStream.Read`, rather
  than relying only on backing-store listings or log searches. Use the intended
  repository's configured credentials without printing them; check for an
  environment override and verify the endpoint, instance, digest function, and
  credential group/partition. An auth failure is not a miss, and a miss with
  another group's key does not establish absence in the intended scope. For
  chunked blobs, distinguish the whole blob, group-scoped manifest, and chunks;
  use supported chunk APIs where useful without assuming endpoint sharing
  makes manifests cross-group. Report RPC status and bytes/hash separately: a
  failed download piped to a hasher can produce the empty-input hash. A current
  read result does not establish whether the original upload succeeded or why
  data disappeared. If scoped access is unavailable, report that gap rather
  than obtaining broader credentials without authority.
- Filecache or OCI reports: separate local executor state, OS behavior, isolation
  flags, and server-visible cache request data.
- Runner-preparation probes: first resolve a representative affected action's
  effective execution properties and container image digest. A repository
  platform default or an image seen in nearby logs is not proof of the image
  used by the selected actions. If that identity cannot be recovered, label
  probes as alternate-workload measurements, not an exact reproduction. Keep
  historical and replacement executor registrations separate, verify actual
  host/executor identity in probe responses, and distinguish warm reuse from
  cold image pull/unpack; fast warm probes do not rule out a cold-path stall.
- Slow input preparation with high file-cache hit rates: trace the timer boundary
  in the affected executor version before interpreting it as network-transfer
  time. Separate input-tree metadata RPCs, directory/symlink creation, setup-limit
  waits, local link/copy operations, and cache-miss transfers where the timer
  includes them. Compare downloaded bytes/files and total input-tree size for
  representative slow actions with executor setup/file-cache latency and app RPC
  latency from the same workload window. A high hit rate alone rules out neither
  expensive local materialization nor large misses; near-zero transferred bytes
  warrant inspecting local setup, without proving a filesystem bottleneck.

## Output

Return the established root cause, or conditional triage when the evidence does
not establish one. Include source references, confidence level, symptoms that
are separate, the smallest decisive next checks, and whether a focused
BuildBuddy skill should take over. Do not label a source-supported possibility
as an observed cause.
