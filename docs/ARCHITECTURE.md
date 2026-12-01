# Architecture and Design Rationale

## Scope

The project is a client-side research orchestration layer over Scite MCP. Scite remains the provider of literature search, Smart Citation, full-text, and library capabilities exposed to the authenticated account. This repository does not reproduce Scite's proprietary corpus or promise unavailable endpoints.

## Layers

1. **Configuration:** environment-backed URL, token, timeout, and audit path.
2. **Transport:** official MCP Python SDK Streamable HTTP transport; an explicitly configured `httpx2.AsyncClient` carries the bearer header.
3. **Discovery:** the MCP server's live tool list is the source of truth for names and JSON Schemas.
4. **Validation:** tool name allow-list plus JSON Schema validation before execution.
5. **Workflow:** discovery, invocation, screening, and explicit evidence-state models.
6. **Audit:** append-only JSONL events with previous-hash linkage and SHA-256 event digest.

## Request lifecycle

```text
Settings -> httpx2.AsyncClient(Auth + timeout)
        -> streamable_http_client(url, http_client)
        -> MCP Client context (initialize/negotiate as required by SDK)
        -> tools/list
        -> schema validation
        -> tools/call
        -> result serialization
        -> audit event
```

## Evidence states

- Citation context: supporting / contrasting / mentioning / mixed / unknown.
- Editorial status: retracted / corrected / expression of concern / none reported / unknown.
- Full-text status is a separate field and is not inferred from citation context.
- `full_text_read` defaults to false and must only be set by a workflow that actually read and assessed the text.

## Audit model

Each JSONL entry contains a timestamp, event name, redacted payload, previous event hash, and current event hash. The verifier detects accidental or deliberate modification of existing entries. This is tamper-evident, not tamper-proof: an attacker able to rewrite the whole file can recompute the chain. Use signed exports or protected remote storage for stronger guarantees.

## Failure handling

- Authentication/transport errors propagate to the caller.
- Unknown tools fail before invocation.
- Schema mismatch fails before invocation.
- Tool-level errors are retained in the returned MCP result.
- Missing metadata remains unknown rather than being guessed.
