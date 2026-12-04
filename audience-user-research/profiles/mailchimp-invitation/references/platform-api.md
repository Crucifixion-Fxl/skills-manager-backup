# Mailchimp invitation operations

The profile contains exactly the operations in `contracts/tool-profiles.json`.
The canonical manifest is authoritative for method/path, operationId, allowed
query keys and required query keys. Host registration must match that inventory.

- Identity and Idea: get_project_personal_key_context; personal_idea_list/create/get.
- Research history/create: personal_research_journey_list/create/status.
- Selection: personal_research_readiness; personal_research_query_capabilities;
  personal_research_prepare_selection.
- Execution: personal_research_journey_form; personal_research_journey_operation;
  personal_research_journey_links; personal_research_journey_campaign_draft.
- Results: personal_research_journey_responses/aggregate/response_rate.

The grouped shorthand above is explanatory, not a new operation alias. Invoke
only complete exact operation names from the manifest.

Use stable keys and the exact revision/Research/materialization run. Materialize
uses an approved selection; sync_mailchimp uses its successful exact run/count.
Omit destination_id for Research sync/draft. Draft body is logical name, subject,
htmlContent and optional textContent, not native recipient selectors; omit sender
and use one `{{ contact.SURVEY_URL }}` href. The server supplies the exact List/
static Segment and native RESUID variable. Reuse source_research_id only within
this Project, never copy a campaign ID or recipient selector.

Responses, aggregate and response-rate require `form_id` query. Report actual
sent denominator or unknown, not the selected/materialized count. Read status
for provider campaign statistics; do not treat sends, opens or clicks as answers.
Historical Brevo results retain their original provider. Unknown old archived/
restored counts remain unknown. Never expose recipient identity or per-user links.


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

## Mailchimp business names and result links

Before offering a custom Mailchimp Tag name, read
`personal_research_query_capabilities` and require
`resource.mailchimp_business_name_available=true`. A missing or false flag means
the deployed Research path does not support naming yet; explain that limitation
and never silently discard a requested name or call Mailchimp directly.

The independent Audience Sync query capability can be true while this Research
flag is false. The top-level `mailchimp_draft_available` and nullable
`mailchimp_unavailable_reason` describe API draft configuration, not custom naming
or a successful provider health check. Do not use either as permission to name a
Research sync. If the user did not request a custom name, leave `segment_name`
absent and retain the deployed default path; never synthesize one from protocol
IDs. If a custom name was requested but this flag is missing/false, stop that sync
and explain the unavailable capability instead of submitting without the name.

For a confirmed new `sync_mailchimp` journey operation, `segment_name` is optional.
When naming is enabled, omission uses the Research title. Names are trimmed, NFC
normalized and bounded to 1–100 Unicode code points without control characters.
If the Research title is outside those bounds, ask for a valid business name;
never silently truncate the title or append protocol identifiers.
The platform freezes the resolved name with the request. Retries preserve the
exact request identity and original body; changing a name is a new user intent,
not permission to replace an uncertain operation. Existing historical requests
retain their original behavior and are not bulk-renamed.

The Tag is the existing Mailchimp static Segment; the parent Audience/List stays
unchanged. A same-name different object is a conflict, not permission to adopt it
or overwrite its members. Before submission, show the proposed business name;
for repeated rounds suggest a meaningful round suffix rather than internal IDs.
A claimed Research revision cannot be renamed by changing its idempotency key.
On conflict, stop and explain the blocked request. A distinct name requires an
explicitly approved new Research and materialization, or operator reconciliation;
never silently create another Research or promise an unsupported revision reset.

Read the exact successful sync receipt before reporting completion or creating
an unsent campaign Draft. Use its `segment_name` and `provider_resource_url` only
when returned; queued target names are not provider success. Missing historical
name/link evidence is unknown, not an invitation to construct a URL from IDs.
Keep the existing form/run/List/Segment binding for the Draft; the display name
does not select recipients. No email send or schedule capability is added.

Reply with a concise outcome overview, known sync/lifecycle counts and the
returned human link. Fall back to the returned platform Research detail link
when no provider link is available. Do not reply with a URL alone or expose
research/run IDs, raw response payloads or pagination markers. Preserve historical
materialization exclusions and their subtraction-before-sampling semantics.

## Shared design library (read only)

Use only the caller's authenticated Project/key. `personal_research_designs_list`
GET `/research-designs` accepts `limit`/`offset`; continue until `has_more=false`.
`personal_research_designs_detail` GET `/research-designs/{source_project_id}/{source_research_id}`
returns safe purpose/title/questions/options/logic and `design_version`. Both require
`forms.read`. All Projects share reusable design by default; ordinary source Research,
answers, emails, audiences, results, Campaign and provider access remain isolated.
Source IDs never replace target `project_id`; never combine keys or read provider APIs.
Unsupported constructs fail explicitly; never describe a partial questionnaire as complete.

The paired KBTV compatibility contract allows question
`properties.none_of_the_above` and ending-screen `properties.share_icons` boolean
flags. Keep their values when returned, including explicit `false`, all questions, choices,
welcome/end screens and jump rules when adapting the returned design. The
`share_icons` field belongs to screens, not questions. Provider type markers and
execution settings are not part of this safe DTO; never reconstruct them from
the source brand or questionnaire title. This bundled contract is a reviewed
producer-feature snapshot, not proof that its API or host client is deployed.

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
