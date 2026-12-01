# Validation Plan and Acceptance Criteria

## Offline software validation

- [ ] Python 3.11+ import and package installation.
- [ ] Ruff lint and format checks.
- [ ] Audit chain verifies after append.
- [ ] Audit verifier detects tampering.
- [ ] Secret-like keys are redacted in audit payloads.
- [ ] Unknown tool names are rejected.
- [ ] Invalid arguments are rejected against the live JSON Schema.
- [ ] Tool-level errors are preserved.
- [ ] Notebook parses as valid nbformat.\n- [ ] Persistent client opens once and closes cleanly; repeated close is safe.\n- [ ] Tool results are bounded, hashed, and delimited as untrusted.\n- [ ] SQLite search, screening, and tool-call summaries are queryable.\n- [ ] Agent uses only live-discovered tools and stops at configured step limit.\n- [ ] Optional OpenAI dependency is not required for offline core tests.

## Protocol capability validation\n\n- [ ] Inspect Scite server capabilities during a live session.\n- [ ] Do not claim sampling, elicitation, or roots support unless the server advertises it and the pinned SDK callback path is implemented and tested.\n- [ ] Verify that no local filesystem roots are exposed by default.\n\n## Live integration validation (requires user credentials)

- [ ] Scite MCP endpoint reachable over HTTPS.
- [ ] Authentication succeeds with user's token or approved OAuth path.
- [ ] MCP connection initialization/protocol negotiation succeeds.
- [ ] `tools/list` returns tool names and schemas.
- [ ] One low-cost, non-mutating read-only tool succeeds with schema-valid arguments.
- [ ] Result serialization preserves relevant structured fields.
- [ ] No bearer token appears in logs, notebook outputs, or audit files.

## Scientific validation

- [ ] Every cited item resolves to a source record.
- [ ] Editorial notices are checked when available.
- [ ] Full-text access and actual reading are distinguished.
- [ ] Study design, population, outcomes, and limitations are extracted only when supported by source material.
- [ ] Evidence context is not misrepresented as causal proof.
- [ ] Every exclusion has a reason and stage.
- [ ] Counts are traceable to the audit record.

## Acceptance statement

The project may be called **offline-tested** after offline checks pass. It may be called **live-integrated** only after the live integration checklist is completed with evidence. Scientific conclusions require separate study-level appraisal.
