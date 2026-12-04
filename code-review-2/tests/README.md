# Code Review Skill Tests

`test_ci_bootstrap_manifest.py` checks the versioned, ordered preload path allowlist, verifies every target exists under this Skill's `references/`, and keeps the aggregate source size within the CI consumer's 64 KiB cap. It also checks the same-revision and successful-path attestation, fallback to normal reads for unavailable or unlisted preload data, stage-specific intake precedence, and the existing bounded-execution trigger. These local contract checks do not prove that CI has installed or loaded the manifest at runtime.
