# Research Mailchimp capability guidance

Issue: https://gitlab.addx.ai/services/audiences/-/issues/95

## Problem and intended behavior

The installed agent Skill rejected the production Research capability response
after the platform added `mailchimp_draft_available` and
`mailchimp_unavailable_reason`. Canonical main `74591283cf8f8e32f4127aefe3ff48f6b7059a22`
already includes those fields in its closed contract. Both saved, sanitized VH/VN
responses validate against that revision without changing the validator or payload.
The compatibility repair is installation of the reviewed current Skill, not another
schema relaxation.

Research custom Tag naming has a separate capability gate from independent
Audience Sync naming and API campaign-draft configuration. A host must read
`personal_research_query_capabilities.resource.mailchimp_business_name_available`
for the exact authenticated Project. A true Audience Sync flag or
`mailchimp_draft_available` cannot authorize a named Research sync.

## Change

- Clarify the distinction in both full and finite invitation Skill guidance and
  their workflow/API references.
- Keep an unrequested `segment_name` absent so the platform resolves its deployed
  default. When Research naming is enabled, that default is the Research title.
- If a user explicitly requests a name but the Research flag is missing/false,
  stop with that capability gap; do not silently submit an unnamed sync.
- Preserve the exact named request on retries, historical unnamed requests and
  existing form/run/destination/lifecycle authority. Do not use technical IDs as a
  substitute business name or rename/adopt foreign existing Tags.
- Add regressions for independent draft/naming flags, strict capability field
  types and Project/revision binding, and omission-preserving requests in both
  full and finite profiles. Refresh profile and distributable hashes with the
  existing generators.

## Verification and rollout

Run the complete canonical unittest suite, pinned Ruff checks, secrets scan and
operation/profile/source-lock checks. Recheck the saved production VH/VN
capability responses offline. Those responses and tests do not prove a deployed
host revision, real provider mutation or successful end-to-end workflow.

The first MR pipeline selected an untagged CN runner and stalled while downloading
the pinned Ruff wheel from PyPI. Both existing jobs now select the verified online
US runner through `default.tags: [us-tech-amd64]`. The pinned tool, Python image,
test commands, packaging checks and no-credential execution boundary are unchanged.
This changes CI placement only; the new pipeline must prove its own result.

The paired Audience MR enables only the existing production Research naming
switch. DATA already consumes the existing named-sync contract; no DATA change
or provider write is part of this Skill update. Install only reviewed revisions
and preserve separately identified host-specific output guidance and compiled-VOC
retirement overlays. Host overlays must not be represented as byte-identical
canonical files.

Rollback reinstalls the previously recorded Skill bundle and host overlays.
No form creation/publication, materialization, contact sync, paid crawl, email
send/schedule, or production application deployment is performed by these checks.
