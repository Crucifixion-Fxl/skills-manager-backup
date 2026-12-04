# Mock PIR device events

Use the **Mock PIR** page (`/video-upload`) in the selected QA Tools Micro App
to generate PIR album events for an approved internal test account. Sign in
through Feishu SSO and enter the target account's email. The page resolves its
IoT `userId` and loads devices. Direct API calls use the integer IoT `userId`.
QA Tools signs the downstream IoT requests server-side.

## Choose and verify the deployment

| Environment | Micro App entry | QA Tools API base |
|---|---|---|
| Staging-US | [QA Tools Staging-US](https://micro-app-platform-us.addx.live/qa-tools-staging/) | `https://qa-tools-staging.addx.live` |
| Prod-US | [QA Tools Prod-US](https://micro-app-platform-us.addx.live/qa-tools/) | `https://qa-tools.addx.live` |

1. Get an explicit environment choice. Open that environment's QA Tools
   Micro App for the UI and use the corresponding base URL for API calls.
2. Before loading devices or submitting, read `GET /api/config` on the
   selected base URL and check the deployed `gitCommit`. Require
   `mockPirEnabled: true`. On a Staging-US build that omits that field,
   read `GET /metrics` on the same deployment and require
   `qa_mock_pir_capability_enabled{environment="staging-us"} 1`. A false flag,
   unavailable readiness signal, or missing route blocks submission.
3. Use that deployment's verified Web SSO session by default, or an approved
   `qatools_` bearer API key for automation. Each deployment separately
   allowlists API-key IDs via `MOCK_PIR_APPROVED_API_KEY_IDS`, and Mock PIR
   requires the key owner to match its creator. Use only credentials from the
   selected environment.
4. Load devices in the selected Micro App or via the API. Verify the account
   and serial number. When using the API, match `environment`, `region`,
   `tenantId`, and `userId` to the approved target and require `selectable: true`.
   This verifies an active PIR-capable device with the internal target as its
   sole effective viewer, including where a base station affects viewing
   rights. For AI object types, require the exact category in
   `supportedAiObjectTypes`. `motion` uses no object classifier.

Prod-US readiness depends on the paired IoT provider and consumer rollout,
the scoped OpenAPI integration, callback routing, and versioned S3 media
access. QA Tools `MOCK_PIR_ENABLED` and IoT `DEVICE_EVENT_PROVIDER_ENABLED`
default off. Treat enablement as a separate release operation by the service
owners. If readiness or target checks fail, stop the submission and report the
observed failure. See the [QA Tools production runbook](https://gitlab.addx.ai/CLOUD/qa-tools/-/blob/3263fded247d58e1da6c3c8f94135fc6976bb5a0/docs/deployment/cicd.md)
and [IoT production provider guide](https://gitlab.addx.ai/CLOUD/iot-service-unified/-/blob/4d43b81bfe6d5aba2afeec519fc9bc923b474d00/docs/architecture/iot-service-unified/iot-service-cloud/index.md).

## Submit the authorized event

1. Load the approved test account and select its verified device. Choose
   `person`, `pet`, `vehicle`, `package`, `motion`, `bird`, or `small_animal`
   based on the scenario and device capabilities.
2. Choose an object-specific bundled sample where available or upload one
   approved `.mp4` file (up to 50 MiB, MIME type `video/mp4`). Submit the
   requested count (`1`–`5`) and choose whether to wait for results. Bundled
   samples on the page are uploaded as files. For direct API calls, send
   `file`. The default deployment returns `BUILTIN_VIDEO_UNAVAILABLE` for
   `videoId`.
3. For Prod-US, obtain explicit confirmation of the exact account, device,
   object type, media, and count before submitting. Check the production
   confirmation in the UI, or send `prodConfirmed=true` only after that
   confirmation for API calls. Confirm again if the selection changes. This
   creates real album records for the test account and may trigger app
   notifications.

### API routes

| Call | Request |
|---|---|
| `GET /api/test-user/list?email={email}` | Resolve an email to an IoT `userId` when needed. Require a unique exact email match marked internal |
| `POST /api/video-upload/devices` | JSON containing the integer IoT `userId`. Returns the deployment and current device eligibility |
| `POST /api/video-upload/mock-upload` | Multipart `userId`, `serialNumber`, `objectType`, `batchCount`, `wait`, and `file`. Send `pollTimeoutSeconds` only for `wait=true`, within the deployment limit. Prod-US requires `prodConfirmed=true` |
| `GET /api/video-upload/tags/{traceId}?userId={userId}` | Read the result of an existing trace using its original user and deployment |

Use the [Mock PIR OpenAPI contract](https://gitlab.addx.ai/CLOUD/qa-tools/-/blob/3263fded247d58e1da6c3c8f94135fc6976bb5a0/api/qa-tools-mock-pir.openapi.yaml)
for exact fields, statuses, and errors.

## Verify and recover by trace

- Keep each item's `traceId`, `status`, and result code. A batch can be
  `PARTIAL` even with HTTP 200. `SUBMITTED` confirms acceptance only.
- Check `verification.gallery`, `playback`, `cover`, and `tags` independently.
  If actual playback or push is part of the request, verify it separately.
- For `UNKNOWN`, a timeout, or a lost response, read the original trace before
  any further submission. A disconnected Prod-US upload stops items that have
  yet to be dispatched. Already dispatched events may still be created.
  If the trace is missing, ask the QA Tools service owner to correlate the
  existing request with its audit record. Keep the outcome `UNKNOWN` until
  it is reconciled.
- When writes are switched off, use the authenticated trace API directly. It
  remains available for the original account while that account is still
  internal and the deployment retains its IoT result-query access.
- `AI_CALLBACK_EXPIRED` means the authorization window ended before a terminal
  AI result was visible. Keep the AI result unverified and retain any proven
  media results. A confirmed `TAG_NOT_FOUND` is a separate result.
- Report the environment, exact target, per-trace result and remaining records.
  Keep credentials and signed playback URLs out of the report.
