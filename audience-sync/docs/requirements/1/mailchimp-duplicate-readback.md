# Mailchimp duplicate-user skip readback compatibility

Root Issue: https://gitlab.addx.ai/DATA/dbt/-/issues/35
Work Item: https://gitlab.addx.ai/lli/audience-sync-skill/-/issues/1

Mailchimp skips all users sharing one forwarding alias, not a representative
contact. `duplicate_alias_count` counts skipped users. Existing missing,
malformed, unapproved-domain and duplicate reasons plus explicit provider
`suppression_skipped_count` conserve against the total skipped_count. Brevo and
historical absent/null suppression metadata retain the old four-reason sum.
All-null historical reason tuples remain unknown. No folded-count field exists.

The Project native readback contract adds optional provider suppression metadata
that Query readback already supports. This compatible client pins the complete
Project contract to pushed Platform !488 candidate eaf033dfb8e0e89e606dfe48cdbcb68df4e2630a,
not a claimed deployed revision. Legacy v2 schema and operation inventory stay
unchanged. Install the client before Platform returns the extension; then add the
nullable duplicate alias column and deploy Platform reader before DATA skip logic.
No sync, provider write, online schema mutation or deployment occurs in this MR.

Tracking decisions: contract validation/metadata transport are machine protocol
steps; explaining existing skip outcomes adds no user action or conversion.
Each step is excluded from new event collection because repeated task reads
would duplicate outcomes. No new analytics SDK, event dimension or staging
report is claimed. Local response tests are not live provider acceptance.
