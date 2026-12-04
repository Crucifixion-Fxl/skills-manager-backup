---
name: qatools
description: Use when QA or developers need to manage internal test accounts, test VIP or subscriptions, replay payment lifecycle events, set VIP expiry, exercise Free License, manage user-center (Golf/neopace) test accounts, or create and verify Mock PIR device events (设备造事件) through QA Tools in Staging-US or enabled Prod-US.
---

# qatools

Use QA Tools for controlled test-account, VIP, subscription, Free License, and
Mock PIR scenarios. Select the operation here, then read only the reference
required for that operation.

## 统一 CLI 登录

无已配置的合法凭据且需要本人/Agent 访问时，先读 [CLI 登录与原凭据消费](references/cli-sso.md)，调用已发行 `saas-access`；AI 处理安装、当前 profile、应用目录、SSO 和身份核验，员工只完成必要的本人授权。原有凭据/命令优先级和业务门禁保留，失败不静默换身份。

## Description

平台接入与 Operations 1–5 的 staging 认证见 [SaaS 接入](references/saas-access.md)。Mock PIR、Free License 和 UC 的认证按各自的操作参考执行。

| Operation | Use when |
|---|---|
| `register-only` | Create one or more internal `@qa.test` accounts without VIP |
| `register-and-vip` | Create a new internal account and provision its initial test VIP |
| `add-vip-to-existing` | Add a test subscription to an existing internal `userId` |
| `mock-vip-lifecycle` | Replay `create/renew/switch/cancel/expire/refund` without real payment |
| `set-vip-endtime` | Move one known VIP record to an exact expiry time |
| `free-license-lifecycle` | Query, create, refresh, revoke, reset, and clean up controlled `1002/1005/1006` scenarios |
| `uc-test-account` | Create, list, mark, or mint a login token for a user-center (Golf/`neopace`) test account |
| `mock-pir` | Generate PIR album events for an internal test account's exclusive device and verify media and tags by traceId |

Operations 1–5 are staging-only unless an authorized qa-tools contributor
explicitly requests the local override. Free License is a separate operation
with explicit `staging`, `pre`, or `prod` environment selection and separate
credentials. Mock PIR has its own deployment, target, and confirmation checks.

Do not use this skill for real customer accounts, production subscription
changes, real payment operations, or production data repair.

## Required routing

Read the linked reference completely when its condition applies:

- For any Operation 1–5 call, read
  [authentication-and-environments.md](references/authentication-and-environments.md).
  It defines token priority, credential handling, staging defaults, 401 recovery,
  and the contributor-only local override.
- For `register-only`, `register-and-vip`, or `add-vip-to-existing`, read
  [account-and-vip.md](references/account-and-vip.md). It defines live product
  lookup, tenant matching, request shapes, pipeline checks, failure recovery,
  cancellation, and output fields.
- For `mock-vip-lifecycle`, read
  [mock-vip-lifecycle.md](references/mock-vip-lifecycle.md). It defines supported
  channels/events, internal-user guards, write/readback sequence, and errors.
- For `set-vip-endtime`, read
  [vip-endtime.md](references/vip-endtime.md). It defines exact row selection,
  epoch seconds, original-value capture, write, and business readback.
- For `free-license-lifecycle`, read
  [free-license.md](references/free-license.md). It defines environment isolation,
  readiness, fixture rules, mutation ownership, the status Oracle, and cleanup.
- For `uc-test-account`, read
  [uc-test-account.md](references/uc-test-account.md). It defines the
  user-center (Golf/`neopace`) register/mark/list/mint-token endpoints, the
  `internal=true` precondition for minting a token, and tenant scope rules.
- For `mock-pir`, read [mock-pir.md](references/mock-pir.md). It defines live
  readiness, internal-user and exclusive-device checks, Prod-US confirmation,
  and result lookup without replay.
- For Operations 1–5, read [api-reference.md](references/api-reference.md) when
  exact endpoint fields, response envelopes, error codes, or local iot-service
  debugging facts are needed.

All references are one hop from this file. Do not follow an old copied procedure
instead of the referenced source.

## Select the operation

| User goal | Operation |
|---|---|
| New account, no VIP | `register-only` |
| New account with VIP | `register-and-vip` |
| Existing `userId` needs VIP | `add-vip-to-existing` |
| Replay a lifecycle event | `mock-vip-lifecycle` |
| Set one existing VIP to an exact time | `set-vip-endtime` |
| Exercise Free License or `1002/1005/1006` | `free-license-lifecycle` |
| Golf app / user-center / `neopace` test account | `uc-test-account` |
| QA Tools 造设备事件 / Mock PIR album event in staging or prod | `mock-pir` |

Do not run `register-and-vip` for an existing `userId`; that creates another
account. Do not translate Free License requests into product, Stripe, or ordinary
VIP operations. Do not route a Golf/user-center request into Operations 1–3;
the UC and iot-service `userId` spaces are not interchangeable (see
[uc-test-account.md](references/uc-test-account.md)).

## Shared execution contract

1. Select exactly one target environment. Operations 1–5 default to staging;
   local requires the explicit contributor-only override. Free License never
   inherits a staging choice for pre/prod. Mock PIR requires an explicit
   environment and uses that deployment's own credentials.
2. Load credentials according to the selected operation's reference. Never ask
   the user to paste a token into chat and never print, log, or persist a token in
   generated output.
3. Resolve the target from authoritative data before mutation:
   - for an existing account, confirm it is an internal test account;
   - for a new-account flow, use a synthetic `@qa.test` identity and verify the
     returned internal mark before relying on the account for later mutations;
   - query the current product list instead of using a memorized `productId`;
   - keep `tenantId` aligned with the account and selected product;
   - select an exact `userVipId`, device, record, or snapshot when required.
4. When the operation can overwrite or clean up existing state, capture its
   operation-specific baseline and recovery identifiers. Never claim ownership
   of a pre-existing record merely because an API returned it.
5. Execute the smallest requested mutation. Stop on an uncertain transport result,
   guard failure, stale snapshot, or unexpected response; read back state before
   deciding whether any retry is safe.
6. Verify the target business state with the operation-specific readback. A 2xx
   response or completed request is not sufficient proof.
7. Report the exact target, operation, returned identifiers, readback result, and
   any residual data or cleanup state. Redact credentials and unrelated personal
   data.

## Rules

- Mutations of existing state target only accounts that qa-tools/iot-service
  proves are internal test accounts. New-account flows must use synthetic
  `@qa.test` identities and verify marking. Caller-supplied email, `userId`,
  tenant, or a UI label is not sufficient proof for an existing target.
- Operations 1–5 use staging and Stripe test mode only. Never map their
  `cus_*`, subscriptions, or mock records onto production customers.
- `mock-vip-lifecycle` is staging-only and requires both the `@qa.test` email
  check and `user.internal == 1` guard. Do not bypass either guard.
- Keep `tenantId` consistent across account, product, quick setup, mock-pay, and
  readback. If the user's brand or Nature/Bird wording leaves tenant ambiguous,
  ask for the tenant before choosing a product.
- Product IDs are numbers. Query `/api/product/list` each time product selection
  is needed; do not cache or hard-code the catalog.
- A failed quick-setup pipeline does not roll back completed steps. Report every
  created account, device, Customer, subscription, or mock transaction before
  proposing recovery.
- Free License uses `FREE_LICENSE_URL/FREE_LICENSE_TOKEN`, not the generic
  staging variables for pre/prod. Its mutation/readiness/owner/cleanup rules in
  `free-license.md` are mandatory.
- Cancellation, cleanup, retry, revoke, and reset are mutations too; apply the
  same target proof, authorization, and readback requirements.

## Minimum output

For success, report:

- environment and operation;
- `userId`, normalized lowercase email, and tenant when applicable;
- exact product/VIP/device/record identifiers touched;
- subscription, Customer, mock transaction, snapshot, or cleanup identifiers
  produced by that operation;
- the business-state readback, not only the request response;
- remaining test data and, when the operation defines cleanup, its cleanup status.

For failure, report the failed step, returned code/message, all earlier steps
that succeeded, data already created, and the next safe action. Never imply an
automatic rollback.

## 平台服务协作

- 规划入口 `testing` / `@testing-desk`，专业分流 `fixture`。待正式绑定及验收。

按[平台服务转交流程](../../agent-harness/service-channel-setup/references/service-handoff.md)核对成员并由 AI 在已绑定的 Buzz Channel 提问或提需求。需要平台方动手时，交给已登记的本机 Buzz Agent，结果回原话题。
