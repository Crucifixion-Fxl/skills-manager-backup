# KBTV design contract compatibility

Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/25
Root Issue: https://gitlab.addx.ai/services/audiences/-/issues/94

## Problem and bounded change

The deployed shared library lists KBTV designs, but its safe-detail projection
rejects their native branching marker, question `none_of_the_above` option and
authored ending-screen settings. A one-question compatibility test does not
establish that the 25-question production rounds or 11-question QA design work.

The paired producer change preserves the question option and screen-sharing
flag as typed safe-design properties. This client pins its exact generated
OpenAPI and keeps strict response validation, target/source identity and binding
revision checks. Both `full` and `mailchimp-invitation` profiles retain the same
two design-only GET operations, existing grants and independent target-form
creation input. No runtime validator is relaxed and no provider access or write
operation is added.

The CLI already preserves non-metadata design properties recursively. Contract
refresh therefore makes these values readable without changing the CLI's
projection or dropping `true`/`false`, questions, choices, logic or screens.
`share_icons` is screen-only; `none_of_the_above` is question-only. Explicit
nullability follows the producer schema, not a client-side guessed default.

Producer contract snapshot: `services/audiences@77646ba38beb1ee6fad64e1ccec0c3f1a15d889d`,
`audience-workflow/api/project-control-plane.openapi.json`, SHA-256
`103cb72a54d7ff586c8680eafb2d944c27999d6af789cd903d95639902e21dff`.
This reviewed feature snapshot is not a merged/deployed API claim.

## Verification and release boundary

Synthetic layouts match the observed sizes of both production rounds
(25 questions, 15 jump rules each) and QA (11 questions, 5 jump rules). They
contain no source questionnaire wording, provider identifiers or participant
data. Both profiles must retain these complete layouts and boolean values,
validate the existing independent form-create input, and reject malformed
flags, cross-surface properties and source/target/revision mismatches.

The same tests fail against the previous bundled contract and pass after this
refresh. Full package tests, generated locks, lint and installed-wheel smoke
remain required. Actual producer-body replay is separate producer evidence;
synthetic client tests do not claim a live provider execution or clone.

Canonical Skill publication targets `main`; this repository has no staging
branch and CI builds/validates the package rather than deploying the Audience
application. This is source distribution, not application production promotion.
The producer MR, this client MR, canonical publication, reviewed Engineering
mirror import and actual host adoption form separate gates. The existing
Engineering mirror candidate is not represented as merged by this MR.

Runtime acceptance remains pending until matching producer and client versions
are deployed: use each target Agent's own key to read all three exact KBTV
designs and verify their safe counts and bindings. Keep source answers, users,
audiences, Campaigns and credentials isolated. Any real independent copy is a
separate confirmed action; no creation, publication, materialization, contact
sync, send, schedule, test email or runtime Skill installation occurs here.

Rollback restores the prior client pin. If the producer still emits the new
properties, the old strict client may reject them; coordinate producer rollback
or retain the matching client. Never bypass validation to conceal that mismatch.
