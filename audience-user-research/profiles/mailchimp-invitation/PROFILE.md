---
name: audience-user-research
description: Project-scoped Typeform recruitment through anonymous Mailchimp synchronization and an unsent invitation draft.
---

Use the finite `mailchimp-invitation` tool profile. This profile supports the normal
Research invitation flow and historical single-Research readback. It does not
advertise native VOC, Idea summary, rename, form editing/publishing, report
publication or CSV export. Those are separate capabilities in the default full profile.

1. Read `get_project_personal_key_context`; use its Project, grants and research track.
2. Discover/reuse the exact Idea and Research with list/get/status, or create them
   when the user has requested a new study. Keep a stable idempotency key.
3. Read Research readiness and query capabilities. Prepare an approved selection
   from advertised criteria or the published source mapping; never write SQL.
4. Create or reuse a same-Project Typeform through the Research form operation.
   This profile does not publish or edit forms. Return the API's exact editor link;
   do not claim a new form is published. Publication can be handled separately by
   the authorized operator before invitations are sent.
5. Submit `operation=materialize` for the approved selection. Full population or a
   requested bounded sample must match expected_count. Poll the exact request/run.
6. When the user requests invitations, submit `operation=sync_mailchimp` for that
   exact successful run/count, omitting destination_id so Platform selects its
   Research-owned target. Never substitute a real mailbox or obtain provider keys.
7. Require an exact successful sync receipt bound to form/run/List before creating
   the unsent campaign draft. Use Platform logical name/subject/htmlContent and
   optional textContent, or same-Project source_research_id. Use one exact logical
   CTA `{{ contact.SURVEY_URL }}`; Platform supplies sender and renders native
   `*|RESUID|*` in the persisted form link and exact static Segment selector.
8. Read status and the API-returned draft URL. Stop at draft: no sending, scheduling,
   direct provider writes or changing contact consent.
9. For results/history use the exact Research status, responses/aggregate and
   response-rate with the required form_id query. Provider sends/opens/clicks are
   marketing metrics, distinct from persisted survey answers. Unknown denominators
   and unsupported counters remain unknown, never zero. Historical Brevo evidence
   is read by its recorded provider, never relabeled Mailchimp.

A successful new cohort replaces the previous one in the same Project/workflow/
account/List: keep overlap, add/restore new members and archive old managed
contacts needed by no other current cohort. Failure/ambiguity requires exact
reconciliation before releasing old demand. Restore never clears unsubscribe,
cleaned or blocklist protection. Report removed_count as Segment removal and
archived_count/restored_count separately only when returned.

Questionnaire-only Projects stop before selection/materialization/sync/draft;
readiness is server-owned. Ambiguous effects stop writes and use exact status
readback. Excluded tools are unavailable; do not fall back to raw HTTP or provider
credentials. See [fixed operations](references/platform-api.md) and
[runtime boundaries](references/runtime-guidance.md).


Historical Audience exclusion requires the actual registered status/discovery tools and a deployed contract supporting
`exclude_materializations`. Ordinary Audience candidates come from
`personal_list_audience_materializations` (`GET /api/platform/v3/projects/{project_id}/audience-materializations`),
using limit1–50 (default20) and returned opaque cursor; an empty page with a next_cursor is not the end.
For earlier Research batches, read each exact `personal_research_journey_status` with optional query
`include_exclusion_references=true` (default reads retain legacy shape), and copy only a successful
materialize receipt's returned `exclusion_reference`. This retains the rsel_ Audience, rrq_ request and exact run;
ordinary candidates retain their aqp_/amrq_/run triples. Do not construct refs from Research IDs or URLs, mix prefixes,
replace history with the latest run, or treat the ordinary discovery list as Research history. A legacy response may
omit the new reference: that is unavailable capability, not permission to fabricate an alias.

Select at most20 exact successful same-Project snapshots across all relevant batches/languages. Pass the returned
triples in criteria.exclude_materializations OR a supported source.exclude_materializations on prepare_selection.
The server and DATA verify immutable proof and subtract the union by tenant/user before counting/sampling. Do not
exclude the whole earlier candidate pool: only successful materialized members, including those not mailed, become
history. Never silently truncate history beyond20, omit an unreadable snapshot, or retry a weaker selection.
Changed history gets a new selection key; ambiguous retries preserve the exact key/body. Prepare_selection persists
an immutable selection and is not pure read-only headcount analysis. Before materialize, confirm the remaining scope
and count; for a deterministic sample of N use operation=materialize, sample_size=N and expected_count=N, bounded by
the approved remaining count. Do not sample first and subtract later. Each Research has one materialization; a new
sampling round requires another Research/Audience, optionally reusing the same-language form. Successful exact run
and count still bind Mailchimp and the unsent Draft. Email/CSV/sent/answered lists are not materialization proof.

A same-study fixed holdout must be configured on a pristine root before form binding/selection, and subsequent
batches/languages must join the same study. The profile has no holdout lifecycle tools: require actual approved
operator/host support, never raw HTTP. Do not re-randomize controls per batch or use sampling as a control assignment.
Protected selection uses structured criteria without criteria.sample_size; invitation sampling belongs in materialize.
Do not promise automatic protection release; current close is unavailable. The profile remains20 operations;
local installation and a bundled contract do not prove host registration or API deployment. No send/schedule is added.

Mailchimp business naming is separately gated: require the live Research query
capability `resource.mailchimp_business_name_available=true` before a new named
sync. Use this Research response, not Audience Sync's naming flag or the separate
`mailchimp_draft_available` flag. If no custom name was requested, omit
`segment_name` and let the platform preserve its deployed default behavior; a
requested name with a missing/false Research naming flag must stop with that
limitation, never silently become an unnamed sync. Optional `segment_name`
defaults to the Research title when enabled, freezes
per request and does not change the parent List. Never drop a requested name when
unsupported or adopt a same-name foreign Tag. After exact successful sync, report
the returned name and `provider_resource_url` with a short overview; absent legacy
fields remain unknown. Keep exact form/run/Segment binding for unsent Drafts, and
preserve historical exclusions and contact lifecycle rules. See the Mailchimp
business naming section in the API/workflow reference.

## Shared design library (read only)

Use only the caller's authenticated Project/key. `personal_research_designs_list`
GET `/research-designs` accepts `limit`/`offset`; continue until `has_more=false`.
`personal_research_designs_detail` GET `/research-designs/{source_project_id}/{source_research_id}`
returns safe purpose/title/questions/options/logic and `design_version`. Both require
`forms.read`. All Projects share reusable design by default; ordinary source Research,
answers, emails, audiences, results, Campaign and provider access remain isolated.
Source IDs never replace target `project_id`; never combine keys or read provider APIs.
Unsupported constructs fail explicitly; never describe a partial questionnaire as complete.

Preserve the returned question `properties.none_of_the_above` and screen-only
`properties.share_icons` boolean flags, including `false`, along with the full
question/choice/jump/screen design. Do not invent native form types or settings;
the paired producer feature and this strict client must both be deployed before
claiming KBTV compatibility. See the API reference for the exact boundary.

Read the complete design -> adapt for the target brand/language -> show revised wording
and preserved logic -> obtain user confirmation -> use existing target Project
`personal_research_journey_create`, then `personal_research_journey_form` with native
`body` to create an independent private questionnaire. Keep stable question/choice refs
and branching, follow existing grants/idempotency rules and read back exact target IDs.
Do not pass cross-Project `source_research_id`, source form URL/ID, Campaign or responses.
Never attach the same source form. Existing creation does not automatically persist
source provenance or enforce its version; report source IDs/design_version as reference
only. Source changes do not update the newly created form.

The library itself is read-only. Creation is a separate user-confirmed action through
existing tools, never an automatic consequence of browsing. No automatic publication,
materialization, synchronization, Campaign creation or sending. Missing registered
tools or unsupported deployed routes mean unavailable, with no raw HTTP/provider
fallback or source Project key substitution. The paired [Audience app MR !498](https://gitlab.addx.ai/services/audiences/-/merge_requests/498) is merged.
Use still requires a deployed matching API and the actual host-registered tools;
a merged MR alone does not prove deployment or native tool registration.
