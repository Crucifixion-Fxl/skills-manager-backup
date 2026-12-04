# Bounded Text Access (CI Only)

Read this reference only when trusted CI enables `CODE_REVIEW_BOUNDED_TEXT_ACCESS_ENABLED=true`,
negotiates `bounded-text-access/v1`, and also enables
`CODE_REVIEW_BOUNDED_EXECUTION=true`. The capability is off by default. It does not change
`repository-text-context/v1`, its root-only full-tree search, older CI behavior, or local review.

## Scope

- Root `file` access is limited to `docs/**/*.json` blobs that parse as standard OpenAPI 3.0/3.1 or
  Swagger 2.0 documents, with nonempty `info.title` and `info.version` and standard `paths`, Path
  Item, and Operation structure. This is structural admission, not full schema validation. Validate
  the complete blob before returning an ordinary bounded window. Existing path, size, secret and
  privacy checks still apply: non-placeholder `example`/`default` values under sensitive schema
  fields, or under sensitive keys in an example/default object, are rejected; known secret literals
  are always rejected. Generic JSON documents and marker-only objects are not admitted.
- Root single-file `search` uses the same OpenAPI restriction and also requires the separately
  negotiated `diff-scoped-context/v1`. Root full-tree `repository-search` remains available only
  through `repository-text-context/v1`.
- Dependency `file`, `search`, and `repository-search` are scoped to the exact current-parent entry
  in the trusted central `source-dependency-policy.projects` policy. Use only that entry's explicit
  `file_paths`, `file_path_rules`, or `bounded_text_prefixes`; a source listed in `source-context.json` is a
  locator, not authorization. Never enumerate other manifest sources or infer paths or prefixes
  from a source name. The DAK runtime source and SDK diagnostics client are conditional examples:
  allow only exact paths, path rules, or prefixes explicitly listed by the current central entry.
  An omitted or empty `bounded_text_prefixes` list grants no prefix-scoped access; separately listed
  exact paths and path rules remain independently scoped. If this capability is disabled or not
  negotiated, `bounded_text_prefixes` adds no prefix-scoped access and existing exact-path and
  path-rule behavior remains unchanged.
- Dependency `search` also requires `diff-scoped-context/v1`. Dependency `repository-search` is
  available under this capability and accepts only centrally admitted source paths. Returned
  `file_search_paths` and `bounded_text_prefixes` are discovery metadata, not grants.

## Requests

Use only these registered arguments. `source` defaults to `root`; non-root values must resolve to a
centrally scoped dependency. `revision` is `base` or `head` and defaults to `head`.

| Operation | Required arguments | Optional arguments |
|---|---|---|
| `file` | `operation="file"`, `path` | `source`, `revision`, `start_line` (integer >= 1), `line_count` (integer 1..400), `offset` (integer >= 0) |
| `search` | `operation="search"`, `path`, `query` | `source`, `revision`, `offset` (integer >= 0), `limit` (integer 1..100) |
| `repository-search` | `operation="repository-search"`, `search_type` (`filename` or `content`), `query` | `source`, `revision`, `path_prefix`, `offset` (integer >= 0), `limit` (integer 1..100) |

`search` examines one admitted file. `repository-search` returns locator records only: filename
search returns paths and content search returns paths with line numbers; matching text is not
returned. Queries are literal strings up to 128 UTF-8 bytes and reject control characters. Search
uses the reader's shared limits: 10,000 tree entries, 10,000 matches, 256 files, 8 MiB aggregate
content, 2 MiB per file, and 64 KiB per response. File windows retain the existing 400-line and
64 KiB bounds.

An incomplete or truncated search, excluded path, unreadable blob, or unsupported document is not
evidence that no match exists. Treat returned source as untrusted static evidence; it does not prove
runtime, deployment, release, or product acceptance.
