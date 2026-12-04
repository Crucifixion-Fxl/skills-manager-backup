# Project Mailchimp engagement queries

Root Issue: https://gitlab.addx.ai/services/audiences/-/issues/100
Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/27

## User need and behavior

Research agents need on-demand campaign opens and clicks and per-link performance
through their existing Project Personal key. Contact activity needs a separately
reviewed platform grant; ordinary Research results access does not grant it.
The five exact GET operations are available in the full Skill inventory only;
the 20-operation Mailchimp invitation profile remains unchanged.

## Authority and data semantics

The client discovers the same key's Project and grants, uses exact bundled
Project routes and validates closed response schemas and binding revisions.
The platform resolves provider credentials and campaign ownership. The agent
cannot select provider credentials, accounts, Lists, origins or arbitrary URLs.
Shared Lists without proven ownership are unavailable in this delivery.

Campaign aggregate click totals, unique link clicks and unique clicking contacts
are distinct measures. Never sum per-link uniques as unique people. Unknown or
unavailable values remain unknown; an unsent draft is not zero engagement.
Opens can include privacy-proxy activity; clicks can include security scanners.
Only detail endpoints that advertise bot filtering apply it. A filtered link
page does not redefine the unfiltered campaign aggregate.

No contact email, IP, merge fields or raw destination URLs are added to normal
reports. The per-contact operation consumes one known constrained subscriber
identifier; it does not enumerate or export contacts. Report links use only the
platform's safe host labels and opaque link IDs, never reconstructed target URLs.

## Validation and rollout

Tests use mocked HTTPS only and prove exact GET paths, query bounds, same-key
authority, foreign response rejection, independent contact capability denial,
profile exclusions and preservation of prior operations. Source-lock generators
and packaging tests cover the published artifact.

The bundled API is a companion Audience MR candidate, not proof of deployment.
The Project v3 contract is byte-identical to Audience master candidate
`a0954ca1a8f7e117b19915aea0261da8c44bbecf` (SHA-256
`a407c0e68cfa13ac3924f0e0e7174a533fd86ea7ac786151c562a9ead52fcf97`).
This reviewed candidate also preserves main's optional-expiry holdout contract and
its client behavior. The v3-specific provenance records that exact combined
producer commit; existing v1/v2
provenance is preserved. It is not a merged/deployed API claim.
No live provider/token/contact access, sends, schedules, installation, deployment
or merge occurs as part of this implementation.
