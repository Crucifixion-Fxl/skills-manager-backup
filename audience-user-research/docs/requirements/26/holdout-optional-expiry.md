# Optional Research holdout expiry

Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/26
Root Issue: https://gitlab.addx.ai/services/audiences/-/issues/98

A recurring study can establish its stable control without an invented end date.
Configure uses an empty JSON object when no expiry is agreed; an explicitly null
`last_batch_expires_on` has the same meaning. SDK omitted body and CLI omitted or
empty envelope body send `{}` for this operation only. Other POST behavior stays unchanged.

The client validates a supplied actual date against response readback. For an
omitted/null date it accepts the producer's validated date or null, so replay can
preserve a previously dated policy. Root configure must still echo its own root;
root and child reads retain the same study identity. Existing authority, finite
operation inventories, invitation restrictions and unavailable close behavior remain.

An undated root may receive one later confirmed date through the same
configure operation. The server uses exact state comparison before assignment.
A differing date on an already dated policy conflicts; omission/null never clears
that date. Null is no planned last-batch cutoff, not an automatic close or release.

Verify empty-object wire data, nullable root/child reads, dated replay, explicit
date mismatch rejection and CLI preservation with local mocked transport. Import
the exact reviewed producer contract and refresh locks before full validation.
Skill deployment and any live policy mutation remain separate acceptance stages.

Reviewed producer feature commit: `50a074290de471863a90a08bdef03b69d8fc8f63`.
Exact `audience-workflow/api/project-control-plane.openapi.json` SHA-256:
`927a0292b77dd3bd2fd52549507f8f254b753bca44319156a9306a25fdd67df9`.
This pins reviewed source and does not claim a live deployment.
