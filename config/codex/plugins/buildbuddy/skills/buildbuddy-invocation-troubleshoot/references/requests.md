# BuildBuddy Invocation Troubleshooting: Request Templates

Use these as copy/paste starting points. Replace placeholders and keep API keys redacted in logs.

## Common shell setup

Use the [shared API setup](../../../references/api-common.md#shell-setup) for
`BASE_URL`, `API_KEY`, `GROUP_ID`, `TZ_OFFSET_MINUTES`, `OUT_DIR`, and `bb_json`.
Choose the authorized deployment and group, then set the task inputs below.
Use distinct cache names when invocation IDs, filters, or dates change.

```bash
INVOCATION_ID='INVOCATION_ID'
```

## SearchInvocation (find recent invocations)

```bash
bb_json search_invocation curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/SearchInvocation" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'", "timezoneOffsetMinutes": '"$TZ_OFFSET_MINUTES"'},
    "query": {
      "groupId": "'"$GROUP_ID"'",
      "updatedAfter": "2026-10-01T00:00:00Z",
      "updatedBefore": "2026-10-02T00:00:00Z"
    },
    "sort": {"sortField": "UPDATED_AT_USEC_SORT_FIELD", "ascending": false},
    "count": 100
  }' | jq -r '.invocation[].invocationId'
```

## GetInvocation (metadata + console buffer)

```bash
bb_json get_invocation curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/GetInvocation" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'", "timezoneOffsetMinutes": '"$TZ_OFFSET_MINUTES"'},
    "lookup": {"invocationId": "'"$INVOCATION_ID"'", "fetchChildInvocations": true}
  }'
```

## Troubleshoot and rerun a workflow

Follow the **Workflow** breadcrumb or `PARENT_INVOCATION_ID` to the parent.
Fetch the parent's invocation using a separate cache name from the child's.
Look for the BEP `WorkflowConfigured` event
at `.invocation[].event[].buildEvent.workflowConfigured` for the action name,
commit SHA, and pushed and target repository/branch. Use the parent build log
and [GetExecution](#getexecution-rbe-executions-for-an-invocation) to diagnose
the runner separately from the child Bazel command. Before rerunning a
canceled workflow, check whether a newer run already superseded it.

- **UI:** Open the parent Workflow and click **Re-run**. Prefer this when
  the original run has different pushed and target refs (for example a fork
  PR), or when a manual dispatch used environment overrides: the UI uses the
  recorded workflow metadata and tries to recover those overrides.
- **Public API:** Use the [documented `ExecuteWorkflow` API](https://www.buildbuddy.io/docs/enterprise-api/#executeworkflow)
  for GitHub App-linked repositories. With an authorized API key, POST this
  JSON to `$BASE_URL/api/v1/ExecuteWorkflow` using the [common API conventions](../../../references/api-common.md).
  Substitute the original values and name the specific action; omitting
  `action_names` runs all configured actions.

  ```json
  {
    "repo_url": "https://github.com/example/project",
    "branch": "feature-branch",
    "commit_sha": "ORIGINAL_COMMIT_SHA",
    "action_names": ["ORIGINAL_ACTION_NAME"],
    "async": true
  }
  ```

The public API doesn't take the old invocation ID or independently set pushed
and target refs. Check the returned action's status and new invocation ID:
with `async: true`, a successful dispatch is not a successful build. If the
response is lost, check for a new run before submitting again. A new run can
cancel an active same-branch run when concurrent runs aren't allowed.

## GetTarget (failed targets + stdout/stderr)

```bash
bb_json get_target_failed curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/GetTarget" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'"},
    "invocationId": "'"$INVOCATION_ID"'",
    "status": "FAILED"
  }'
```

Look for `actionEvents[].actionExecuted.stdout` / `stderr` (files may have `uri` or inline `contents`).

## GetExecution (RBE executions for an invocation)

```bash
bb_json get_execution curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/GetExecution" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'"},
    "executionLookup": {"invocationId": "'"$INVOCATION_ID"'"},
    "inlineExecuteResponse": true
  }'
```

## SearchExecution (filter by repo/branch/time window)

```bash
bb_json search_execution curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/SearchExecution" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'"},
    "query": {
      "repoUrl": "https://github.com/buildbuddy-io/buildbuddy",
      "updatedAfter": "2026-10-01T00:00:00Z",
      "updatedBefore": "2026-10-02T00:00:00Z",
      "invocationStatus": ["FAILURE"]
    },
    "count": 100
  }'
```

## GetCacheScoreCard (server-side cache request logs)

```bash
bb_json get_cache_scorecard curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/GetCacheScoreCard" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'"},
    "invocationId": "'"$INVOCATION_ID"'",
    "orderBy": "ORDER_BY_DURATION",
    "descending": true
  }'
```

## GetEventLogChunk (build log text)

```bash
bb_json get_event_log_chunk curl --fail-with-body --silent --show-error "$BASE_URL/rpc/BuildBuddyService/GetEventLogChunk" \
  -H 'Content-Type: application/json' \
  -H "x-buildbuddy-api-key: $API_KEY" \
  --data '{
    "requestContext": {"groupId": "'"$GROUP_ID"'"},
    "invocationId": "'"$INVOCATION_ID"'",
    "minLines": 500
  }'
```

## Download artifacts via /file/download

Raw build events:

```bash
curl -L "$BASE_URL/file/download?artifact=raw_json&invocation_id=$INVOCATION_ID" -o "$OUT_DIR/${INVOCATION_ID}_raw.json"
curl -L "$BASE_URL/file/download?artifact=raw_proto&invocation_id=$INVOCATION_ID" -o "$OUT_DIR/${INVOCATION_ID}_raw.proto"
```

Build log (requires attempt number, usually `invocation.attempt`):

```bash
curl -L "$BASE_URL/file/download?artifact=buildlog&invocation_id=$INVOCATION_ID&attempt=1" -o "$OUT_DIR/${INVOCATION_ID}.log"
```

Execution profile (RBE only, needs execution_id from GetExecution):

```bash
EXECUTION_ID=<EXECUTION_ID>
curl -L "$BASE_URL/file/download?artifact=execution_profile&invocation_id=$INVOCATION_ID&execution_id=$EXECUTION_ID" -o "$OUT_DIR/${EXECUTION_ID}.pb.gz"
```

Bytestream file download (from File.uri):

```bash
BYTESTREAM_URL='<BYTESTREAM_URL>'
curl -L "$BASE_URL/file/download?invocation_id=$INVOCATION_ID&bytestream_url=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))' "$BYTESTREAM_URL")" -o "$OUT_DIR/output.bin"
```

## gRPC alternative (grpcurl)

```bash
grpcurl \
  -H "x-buildbuddy-api-key: $API_KEY" \
  -d '{"requestContext":{"groupId":"'"$GROUP_ID"'"},"lookup":{"invocationId":"'"$INVOCATION_ID"'"}}' \
  app.buildbuddy.io:443 buildbuddy.service.BuildBuddyService/GetInvocation
```
