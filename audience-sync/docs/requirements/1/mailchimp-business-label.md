# Mailchimp business Tag naming client

Work Item: https://gitlab.addx.ai/lli/audience-sync-skill/-/issues/1
Root Issue: https://gitlab.addx.ai/DATA/dbt/-/issues/35

The Project Query client accepts optional `segment_name` only when the live
capability advertises business naming. It normalizes the input, rejects controls,
and verifies that the returned frozen name matches an explicit request. The
updated closed schema accepts the optional capability and result fields; old
responses remain readable. The upstream OpenAPI revision and byte hash are pinned
to the exact Platform commit, not a claimed deployment.

Agent instructions describe Mailchimp's static segment as the existing Tag,
default to the plan name when enabled, preserve unknown historical names, and
explain that a queued target name is not provider success. A collision requires
a different name and must not cause adoption of an unrelated Tag. Links are
displayed only when returned by Platform.

## Rollout

Upgrade this closed-schema client before Platform begins returning new fields,
even while the naming gate is false. Deploy DATA v4 before enabling the Platform
producer. Canonical instructions must merge to main before the existing attested
Platform importer can consume them. This branch is a source implementation;
installation, actual service rollout, and provider acceptance are pending.

## Validation boundary

Offline tests cover missing/false/true capabilities, name normalization and
limits, exact name response binding, historical responses and provenance.
L3_EXECUTION_EXPLAINED: no v4 service rollout or real cohort was authorized in this
change; network, storage and provider substitutes do not prove deployed success.
No new telemetry pipeline is added. Existing safe errors, request status and
returned links provide diagnostics. No mail, synchronization or provider rename
is performed by this code review or MR creation.
