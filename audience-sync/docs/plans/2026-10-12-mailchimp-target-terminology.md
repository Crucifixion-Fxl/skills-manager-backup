# Mailchimp target terminology follow-up

Work item: [canonical Audience Issue 1](https://gitlab.addx.ai/lli/audience-sync-skill/-/issues/1).
Root: [DATA Issue 35](https://gitlab.addx.ai/DATA/dbt/-/issues/35).

Correct the active semantic instructions, native Agent entry and evaluation scenarios after the normal Mailchimp migration. Keep dated Brevo rollout plans and provider-bound historical contract tests as history.

The reviewed Audience producer `services/project_sync_reads.py` distinguishes the configured target from the created resource. Capability `kind=mailchimp,target_type=list` selects the parent Mailchimp List, not a new child List. The internal/Admin sync detail returns `destination.channel=mailchimp`, its configured target label in `destination.display_name`, and `destination.target.type=segment`; target ID/name come from the exact `segment_id`/`static_segment_name`, and `parent_id` is the configured List ID. The current target external URL is null. Missing names/links remain unknown, and neither IDs nor naming conventions authorize fabrication or direct provider calls.

Historical internal/Admin Brevo readback remains `channel=brevo`, configured Folder label and actual `target.type=list`, stored `list_name` and returned Brevo List URL. This does not authorize a new Brevo sync or provider switch. Existing historical URL, schema and replay tests remain unchanged.

Keep materialized counts separate from Segment additions/removals/skips and contact archived/restored counts. Do not infer final List size, delivery, invoice savings or send authority. No runtime API, contract revision, upstream API pin or operation registry changes are needed.

Validation uses the existing full unittest suite, secret checker, offline preflight and operation-registry/source-lock checks. Root regenerates the canonical repository lock through its official generator after reviewing the doc/evaluation changes; generated downstream semantic copies are imported only from the subsequent reviewed merged main. Source merge and deployment remain separate gates.


## Public projection correction after source MR 45

MR 45 compared the internal producer destination to the Agent documentation but missed the public DTO projection. That claim was incorrect: the public personal sync route applies `safe_sync`, projecting only `PersonalProjectSync.model_fields`; the DTO and native Agent validator reject extra destination fields. The public query sync also exposes only its declared binding/aggregate/link fields, not actual Segment name. Internal/Admin labels, target IDs and `static_segment_name` are not Agent-readable evidence through these public APIs.

The follow-up supersedes the preceding paragraph's destination output mapping for the public Skill. Keep the Mailchimp parent List/static Segment concept, but actual Segment name remains unknown. Reuse only an already validated capability label for the exact selected destination/revision; do not claim it is a real provider List name. Remove the supplement `get_project_sync` name lookup and prohibit Admin/provider/ID-derived fallbacks. Personal Project sync observations omit archived/restored counts. The query-sync schema declares nullable archived/restored counts; report them separately only if actually provided, otherwise unknown. Historical Brevo public query-sync List links remain supported; historical destination/name fields stay internal.

Exercise the actual pinned source SDK response validator with a legitimate closed aggregate personal sync, the ordinary query sync and a null Mailchimp link. Inject internal `destination` into both responses and require rejection; require rejection of archived/restored fields in personal observations but preserve these declared nullable aggregates in query-sync responses. This regression protects the public boundary independently of instruction string assertions. No API pin, OpenAPI, registry or SDK runtime behavior changes.
