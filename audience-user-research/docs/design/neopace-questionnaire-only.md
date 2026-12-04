# Neopace questionnaire-only guidance

The Audience Project self-context now reports `research_track`. For
`questionnaire_only` Projects such as Neopace, the Agent can still create and
read Ideas and Research, discover/run native VOC Actors, inspect owned Datasets,
and publish reports. The track only removes the warehouse audience and Brevo
distribution continuation.

Neopace and other Projects may use the same Typeform account, but a Typeform
display URL proves only account ownership, not Project ownership. A
`questionnaire_only` Research must create a Project-owned form with native
`body`, or reuse a form already bound to another Research in the same Project
via `source_research_id`. Do not pass a bare `form_url` or a materialization
batch. Create/attach does not publish; publish on confirmation, then read the
exact bound form and persisted answers. Answers without invitation identity
remain `unmatched`.

For `materialized_audience`, the existing URL-attach and optional
selection/materialization/Brevo/Draft guidance remains unchanged. This Skill
change is documentation-only and depends on the corresponding Audience API
Neopace Project implementation; it does not itself enable Neopace or change a
provider credential.
