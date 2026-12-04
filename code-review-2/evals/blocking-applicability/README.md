# CI blocker applicability evaluation

These cases assess whether the reviewer distinguishes concrete current-diff risk from ordinary evidence limitations.
Three cases are sanitized from published Job notes 2681980, 2682211, and 2682162; they retain the evidence
relationships and omit source bodies and credentials. The firmware case isolates an unknown baseline without
a change-specific question. The dependency cases distinguish a missing upstream receipt from a fixed API break
in the exact lockfile-bound version.

The evaluator should grade the semantic outcome in `rubric.json`, not require exact wording. These fixtures do
not reproduce CI tool calls, prove the named source evidence exists, or change the optional CI assessment
contract. Run them with the current code-review Skill; do not show the rubric to the responding reviewer.
