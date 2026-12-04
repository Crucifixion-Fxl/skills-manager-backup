# Configure and read a recurring Research holdout

Work Item: https://gitlab.addx.ai/lli/user-research-skill/-/issues/26
Root Issue: https://gitlab.addx.ai/services/audiences/-/issues/98

A recurring study must configure its stable 5% control policy on a pristine root
Research before binding a form or preparing a selection. Production already
advertises holdout availability for VicoHome. The full Skill profile exposes the
existing typed configure and read operations with the Project key's
`research.prepare` action. The finite Mailchimp invitation inventory stays
unchanged, and neither profile adds a close, scheduling or sending operation.

The client uses the verified Project for the route. The existing server response
is an unwrapped HoldoutStatus. A configure response must echo the root and any explicitly supplied expiry
date. An omitted/null expiry may return null or preserve an existing date; see
[optional expiry](holdout-optional-expiry.md). A read from a joined Research returns its anchor ID;
the caller checks it against the approved study before continuing. Preserve
strict response validation and block cross-Project targeting before transport.

Test the exact root configure, child read, wrong-root response rejection and
restricted-profile denial using local fixtures. This MR delivers Skill source.
Host installation and any actual study configuration are separate actions.
