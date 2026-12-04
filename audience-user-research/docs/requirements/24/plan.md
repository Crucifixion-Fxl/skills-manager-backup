# Historical Audience exclusions for Research

Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/24
Root Issue: https://gitlab.addx.ai/services/audiences/-/issues/91

## User outcome

A Research operator can exclude selected previously materialized Audience batches
from a new selection. The requested exclusion must never disappear silently.

## Implementation

The full and mailchimp-invitation profiles expose the fixed read-only
personal_list_audience_materializations operation. The restricted profile grows
from 17 to 18 operations without adding send, schedule or other provider effects.
Discovery follows opaque cursors even across empty pages. Selection carries up
to 20 exact audience/request/run triples in criteria.exclude_materializations or
source.exclude_materializations. The producer subtracts the snapshot union by
tenant/user before counting and sampling. The client preserves the exact payload,
validates the schema and reports errors without retrying a weaker selection.

Documentation requires actual registered tools and deployed contract support.
Missing discovery, old schemas and unreadable snapshots stop the request. The
existing materialize/sync/Draft journey uses the resulting approved selection
and exact successful batch; idempotency and no-send boundaries remain intact.

## Provenance and release boundary

The bundled v3 contract byte-matches services/audiences feature commit
4946e4644e762d4bfd7be8a4b3316de1ea3150b9, marked reviewed_feature_commit. This is
not a backend deployment assertion. Hosts import this Skill only after canonical
main merge, refresh profile hashes and verify the actual 18-operation inventory.

This MR is production-non-promotion: the repository has no staging branch or
staging promotion workflow. Live branch inventory on 2026-11-17 has main and
feature/fix branches; recent merged MRs !150, !151 and !152 target main directly.
The CI file runs lint and verification, not environment promotion. Backend and
host deployment remain separate gates under the Root Issue.

## Validation and acceptance

155 offline tests passed, including real client transport for empty-page cursor
continuation, both selection forms, omitted-field compatibility, malformed and
over-limit references, and 404/409 no-weaker-retry behavior. Profile tests assert
the 18-operation inventory and unchanged forbidden operations. Ruff lint/format,
secret scan, compileall, operation/profile/source locks and diff checks passed.
No live materialization, synchronization or messages were performed. API runtime
rollout and installed host adoption remain pending, not implied by these tests.


## CI dependency delivery correction

On pipeline394835 the original Ruff job2956846 remained downloading the11.6MB
wheel for775seconds, then one authorized retry2957946 reproduced the stall.
Neither reached the lint checks, so neither is a passing validation result.
An attempted correction used the company-approved anonymous Nexus PyPI proxy
with30second network timeout and2retries. Fixed Ruff0.11.13, TLS
validation, all checks and offline wheel-install smoke tests remain unchanged;
no new credentials, extra public index or runner configuration is introduced.
The exact Linux wheel downloaded anonymously in8.92seconds locally and its
SHA256 matched the proxy index (4ffbc82d70424b275b089166310448051afdc6e914fdab90e08df66c43bb5ca9).
Runner reachability is pending the replacement CI, not established by this
local download. The proxy policy is the addx-nexus-usage company Skill.


The Nexus attempt is reverted in the final implementation. A parallel Sync job
on the same runner network reported Nexus ConnectTimeoutError despite the local
successful download. This is evidence of a runner-network delivery blocker,
not a missing credential. The original CI source and all checks are restored;
no new mirror, secret, runner setting or check bypass is introduced. Canonical
main publication remains gated on successful CI. An available GitLab native
auto-merge may be requested for the exact head, but a failed pipeline must not
merge. Host installation of reviewed candidate bytes is only offline adoption,
not canonical main publication or production API acceptance.
