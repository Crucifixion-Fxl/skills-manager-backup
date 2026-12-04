# Research Mailchimp business names and result links

Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/23
Root Issue: https://gitlab.addx.ai/DATA/dbt/-/issues/35

## Behavior and scope

The full and Mailchimp invitation profiles use the platform Research naming
capability, pass an optional business Tag name through the existing sync
operation, and read successful names and exact provider links through existing
journey status. Replies contain an overview and returned human links, not raw
identifiers. The parent Audience/List, suppression/archival, historical exclusions
and unsent Draft boundary remain unchanged. No operation is added for naming.

A name is normalized and frozen by the platform; no local provider operation or
recipient selector is introduced. Disabled/missing capability is reported rather
than silently dropping explicit user intent. Existing requests remain readable.

## Dependencies and publication

This branch retains exact historical-exclusion candidate
`cb966e3d33a71e7492ce91d78684f5e309dc1944` from MR !153 as an explicit ancestor.
That MR was still open at preparation time; this is not a claim it merged. Its
operations, profile restrictions and snapshot validation remain intact. Host
overlays are not imported into canonical source.

The bundled contract must be byte-identical to the producer commit named in
`contracts/source.json`; source locks never claim an unmerged commit is main.
Deploy the compatible DATA consumer and platform producer before enabling
Research naming. Canonical merge, host import and live acceptance are distinct
steps. This MR does not deploy hosts, enable a gate, synchronize contacts, rename
a real Tag, create a real Draft or send messages/emails.

## Validation

Offline tests cover both profiles, request name pass-through, rejected malformed
names, live capability shape, new and historical receipt readback, exact
operation grants and no weaker fallback on a naming error. Existing exclusion,
lifecycle and profile tests must continue passing. Run source/operation/profile
locks, lint and secret checks after the exact producer snapshot is pinned.

## Release mode and bounded recovery

Production-non-promotion: live branch inventory on 2026-11-19 returned 66
branches and no `staging`; this standalone Skill CI has only lint/verify stages.
Platform/DATA deployment gates remain separate; no Skill CI result proves them.

Research synchronization remains singleton per Research/revision/operation. A
name conflict cannot be repaired by replacing the name with a new idempotency
key. The agent presents a business-readable round suffix before submission when
needed, then stops on a claimed conflict. A new Research/materialization needs
explicit approval; this increment does not introduce a reset/reclaim endpoint.

## Recorded offline evidence

- Exact producer snapshot: `8e568bf1c21b4a93b8a2ab1227ec61f9eadb6533`;
  Project OpenAPI SHA-256 `b49a315c348f643d0e3df6e51919ca1c58371c5f13d44fa69a80d3177f294881`.
- All 160 offline unit tests passed. After aligning error/link fixtures to the
  actual producer vocabulary, the five focused naming tests passed again.
- Ruff 0.11.13 lint/format, source/operation/profile locks and secret scan passed.
- Missing/false capability and historical absent/null receipt fields retain
  compatibility; both profiles preserve the existing fixed operation inventory.

These are offline client/contract checks, not evidence that a real Tag was
renamed, a live host adopted the Skill, or any message/email was sent.
