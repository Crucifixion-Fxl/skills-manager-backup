# Audience logical relationship paths

Issue: https://gitlab.addx.ai/services/audiences/-/issues/92
Accepted requirements: services/audiences#92-requirements-a2
Artifact hash: ad2bbf39dd8b5d6664be9e49b028abf4a6620fa938f2c2d5e2c266a1b484b4a6
PO receipt: https://gitlab.addx.ai/services/audiences/-/issues/92#note_1181440

## Goal

Follow the authenticated Project online capabilities through logical edges,
including advertised multi-hop relationship filters. Keep role and package
conditions on the same device path. Do not infer hardware edition from missing
or ambiguous packaging, or require a default admin/shared role.

## Boundary

Audience owns business tables, keys, fields and registry semantics. The Skill
uses only logical relation/edge/field IDs from current capabilities and never
constructs SQL, physical table names or scope values. Aggregates remain rooted
at the profile; their row filter cannot introduce relationships or aggregates.
Missing advertised paths are unsupported, not permission to bypass validation.

Before this change the canonical Python client rejected all non-root relationship
nodes in check_logical_path. The implementation relaxes only relationship
traversal to match an advertised from/to edge, retaining typed fields,
quantifiers, complexity and root-only aggregate checks. No API endpoint or
operation/schema-source pin changes.

## Validation

The legitimate multi-hop preflight test first failed with the old client and
passes with the new implementation. Real fixed-client tests cover capability
discovery, create and exact criteria readback, plus rejection of unadvertised or
reversed paths and nested aggregate shapes before POST. All 177 unit tests,
secret scan, operation/source lock checks, compile and pinned Ruff 0.7.4 checks
passed. An offline wheel build and isolated installation smoke also passed;
this is test installation evidence, not a deployed Agent upgrade.

## Delivery

This repository uses main with no staging branch. Candidate guidance/client is
reviewed on its feature branch. It is not installed or imported into Audience
until merged to canonical main and consumed through the regular exact-main
import/source-lock workflow. No deployment, production request or provider
mutation is part of this change.
