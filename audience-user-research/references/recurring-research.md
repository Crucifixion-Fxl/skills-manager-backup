# Recurring Research batches

This is a generic execution guide, not a fixed questionnaire, locale list, sampling quota or authorization.
Use the Human's study plan and actual Project capabilities. A saved plan does not create resources or grant effects.

## Project, study and batch identities

A Project can contain multiple Research batches for the same study. Each batch/language Research has its own
Audience and at most one materialization. Keep the exact returned Project, Idea, Research, selection and run IDs.
Reuse an explicitly selected same-Project Idea where appropriate rather than creating a new decision brief each week.
If the study has multiple languages, each language may have a separate questionnaire and criteria; use the actual
language field/value mapping, not country as a substitute. Reuse the same-language form through `source_research_id`;
the current Research and batch must still own the invitation link and response attribution. Reusing a form does not
reuse its Audience or the source Research's invitation URLs. Describe native form and campaign effects separately.

Business questionnaire fields that can be recovered from the approved profile join need not become extra hidden
fields. This does not remove Platform's mandatory `uid`, `research_id` and `batch` binding parameters.

## Configure a stable study holdout before form binding

When the Human requested a same-study holdout, verify deployed capability and the host's reviewed operations first.
The root Research must be pristine: configure the policy before attaching/creating a form, preparing a selection or
materializing. Later Research create requests use the verified anchor's exact `holdout_study_id` to join that same
study; do not invent the ID or reuse an unrelated study. Do not finish ordinary form-first
setup and then attempt to retrofit a policy, or create a separate anchor for every language/week.

The full profile can configure and read the policy when the Project key grants `research.prepare`.
First confirm the intended root and stable 5% control with the Human. An end date is optional; do not invent one.
On a deployed contract that supports an optional expiry, configure the pristine root with `body: {}` when no date
has been agreed. If the Human approved a date, send `last_batch_expires_on` in YYYY-MM-DD format.
An omitted field or explicit `null` means no new date instruction. Readback may contain a date or `null`;
`null` means no planned last-batch cutoff, not automatic release or permission to close the study.

If acknowledgement is uncertain, read back through `personal_research_get_holdout` before deciding whether to repeat
the exact request. Verify `study_research_id` equals the intended root and `control_basis_points` is 500.
An explicitly supplied date must match readback. An empty/null replay keeps any existing dated policy unchanged;
it cannot clear that date. After joining each later Research, read its policy and verify the same root, including
when the date is `null`. Missing optional-expiry support is a capability gap, not a reason to guess a date.

An undated root can receive one later date confirmed by the Human on the same study. Read the exact root policy
first and use the existing configure operation; the server checks the unchanged study state before assigning it.
Once a date is set, a different supplied date conflicts (409). Preserve the existing policy and resolve that conflict
with the Human; do not create another anchor or clear the date to bypass it.

The Mailchimp invitation profile requires an authorized full-profile host or operator for this step.
A missing or false `holdout_available`, unavailable tool or mismatched readback stops protected effects.
Close is outside the Skill inventory. Use only the registered operations.

The current policy assigns the stable user to a 5% expected control bucket before business qualification. Keep the
same study identity across weeks/languages; do not re-randomize controls or use `sample_size` to implement them.
Both arms use the same qualification rules, controls are counted but never invited, and a small subgroup need not
contain exactly 5%. Protected selection criteria cannot use `sample_size` or the existing-table source variant;
use approved structured criteria and put invitation sampling in the materialize request instead.

Study-end release is not automatic. The current close operation is unavailable (503); do not promise a timed expiry
or a successful next-study regrouping. Preserve protection and track the Human's observation/report completion gates.

## Exclude successful prior samples, then sample again

The sequence for a later batch is:

```text
same-study stable control assignment
→ common qualification and batch/language filters
→ exclude union of chosen successful historical Audience snapshots by tenant/user
→ approve the remaining selection and count
→ deterministic materialize-time sample (or full remaining cohort)
```

The first pilot excludes no study history unless earlier successful cohorts actually exist. Later batches exclude the
members that were successfully materialized, including those not subsequently mailed; do not exclude the entire
earlier candidate selection, failed/pending materializations or an inferred sent/answered list. Include chosen history
across languages and all relevant batches, so a language change does not invite a previously materialized user again.

For a previous Research, read its exact `personal_research_journey_status` with
`include_exclusion_references=true`. The default read keeps the legacy receipt shape. Use only the successful materialize
receipt's returned `exclusion_reference`, with these existing keys:

```json
{"audience_id":"rsel_<returned-id>","materialization_request_id":"rrq_<returned-id>","materialization_run_id":"<returned-successful-run>"}
```

Copy the returned object; the placeholders above are explanatory, not IDs to invent. The `rsel_` identity is the
Research Audience selection, while the `rrq_` identifies the exact successful materialization request. A Research ID,
Audience detail URL, selection ID alone or unverified receipt/run is not an exclusion reference. An older server may
omit this field: report the unavailable Research exclusion capability, never fabricate an `aqp_`/`amrq_` alias.

Ordinary Audience history remains discoverable with `personal_list_audience_materializations`, retaining its returned
`aqp_`/`amrq_`/run triple. That discovery endpoint is not a list of Research history. Do not mix prefixes within a
reference or silently replace a pinned batch with the latest run. Both kinds must be same-Project and successful;
Platform and DATA independently verify the immutable snapshot proof before use.

Roll out the DATA resolver before enabling Platform's usable Research exclusion references, then adopt this client
and host Skill against that reviewed producer contract. A newer client cannot supply the missing DATA validation.
Neither this ordering nor a successful file sync establishes that a real protected pilot has run.

Pass the chosen returned references in `criteria.exclude_materializations`, or in `source.exclude_materializations`
only where that source mode is supported. This is a selection change: use a new stable selection key, preserve the
exact body on ambiguous retries, and keep the resulting approved selection and count. At most 20 historical snapshot
references are accepted in one request. Do not silently truncate older history; beyond that bound, report the limit
and require an approved platform-supported plan before proceeding.

Before materialization, read back the exact selection, fixed history, study/batch scope and remaining count, and obtain
the required Human confirmation. For a sample of N, `operation=materialize` uses integer `sample_size=N` and
`expected_count=N`, bounded by the remaining approved count. Omit `sample_size` for the full remaining cohort.
Exclusions apply before sampling/limit, not after sampling to leave an undersized cohort. Poll the exact request/run;
only its successful receipt becomes history for another batch. Another sample requires another Research.

## Subscription qualification and read-only analysis

Read the live registry before choosing fields. Subscription predicates for channel, cycle, cancellation, expiry,
outcome and SKU must all occur inside one relationship `where` to match one observation. Separate `exists` clauses
can stitch unrelated subscriptions. Freeze the UTC date bounds and required dataset selectors, check source coverage,
and preserve NULL/unknown semantics. A cancellation-record window is a proxy, not proof of renewal-off-at-expiry or
complete exclusion of billing failure. `dt+1=expiry` alignment does not itself prove observation maturity. The source
registry version and project-specific SKU catalog must come from current evidence, not a generic Skill example.

`personal_research_prepare_selection` compiles, previews and persists a selection; it is a write, not a zero-write
headcount check. If only read-only analysis is authorized, do not create a Research/selection merely to obtain counts.
Separately authorized Superset analysis may be supplied by an authorized analyst outside this Skill's closed execution
path. Attribute that identity and query evidence accurately; SQL Lab may retain query history/audit/cache records.
Such aggregate results do not equal an approved Platform selection or bypass the materialization preflight/confirmation.
