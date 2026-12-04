# Recurring Research Audience guidance and client compatibility

Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/26
Root Issue: https://gitlab.addx.ai/services/audiences/-/issues/98

## Problem and resulting workflow

The current client accepts immutable ordinary Audience (`aqp_`/`amrq_`) exclusions, but recurring Research batches need
successful Research Audience (`rsel_`/`rrq_`) snapshots. A prior Research's candidate selection or run ID alone is not
authority to exclude its users. The producer must return a verified exact exclusion reference on the materialize receipt.

The client imports the reviewed producer contract and retains its closed inventory. Existing Research status uses the optional
`include_exclusion_references=true` query to return a successful receipt's `exclusion_reference`; default reads retain
the legacy shape, and legacy omission stays readable. The Agent copies that reference into
selection criteria alongside the existing ordinary Audience references. Schema validation rejects malformed or mixed
prefix pairs before transport. No new endpoint, provider credential or send/schedule permission is introduced.

The guidance records per-batch Research/Audience identities, same-language form reuse, stable same-study controls,
pristine holdout setup before form/selection, successful-history exclusion before deterministic materialize sampling,
the 20-reference bound and readback/confirmation gates. A bundled holdout route is not a registered native operation;
missing lifecycle tools require an approved operator. Current close HTTP 503 is not represented as automatic release.

Subscription qualification stays same-observation and capability-driven. Project-specific languages, SKU catalogs and
questionnaires remain project references. Separately authorized Superset analysis is attributed external evidence,
not an execution fallback or substitute for Platform materialization approval. Bridged host replies may publish cards.

## Validation and adoption

Test both full and restricted profile transports from prior status readback to the next selection, mixed prefix
rejection, exact-reference/body preservation and legacy omission. Run the complete canonical client tests, Ruff,
secret scan, generated operation/profile/source-lock checks and wheel package smoke. Keep the profile operation set
unchanged; refresh prompt hashes and contract provenance together.

Platform and DATA changes must be independently reviewed and deployed before claiming live Research exclusion support.
The adoption order is DATA resolver, matching Platform producer, then this client and its host projections.
A merged Skill, imported host files and an actual native invocation are distinct acceptance stages. Deployment should
preserve host-owned projections/configuration and verify exact file hashes; this work runs no real cohort or campaign.

Reviewed producer provenance: services/audiences feature commit
`ebf35957a909e4abac1a95dd76cf345e72fe456c`, file
`audience-workflow/api/project-control-plane.openapi.json`, SHA-256
`432b2f2c1fe869916a8d94dfcd390c3349fe3feea5aa35f1535e341e26d3e7be`.
The v1/v2 contract bytes remain unchanged. This pin is a reviewed feature commit, not a live deployment claim.
