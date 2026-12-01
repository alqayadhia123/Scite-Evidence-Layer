# Architecture and Design Rationale

## Scope

The project is a client-side research orchestration layer over Scite MCP. Scite remains the provider of literature search, Smart Citation, full-text, and library capabilities exposed to the authenticated account. This repository does not reproduce Scite's proprietary corpus or promise unavailable endpoints.

## Layers

1. **Configuration:** environment-backed endpoint, bearer token, timeouts, output budget, agent step limit, and artifact paths.
2. **Transport:** official MCP Python SDK Streamable HTTP transport with an explicitly configured `httpx2.AsyncClient`.
3. **Session lifecycle:** `connect()` retains the initialized MCP client and HTTP transport in an `AsyncExitStack`; `close()` releases both. One-shot session use remains supported.
4. **Discovery and validation:** live `tools/list` responses are authoritative. Unknown names are rejected and arguments are validated against the discovered JSON Schema before `tools/call`.
5. **Orchestration:** optional asynchronous OpenAI tool-calling loop, using opaque local aliases mapped to discovered MCP names, with a hard maximum number of tool-call rounds.
6. **Context boundary:** results are serialized with a full-result SHA-256 digest, bounded preview, explicit untrusted-data marker, and heuristic instruction-like-content flag.
7. **Research persistence:** append-only JSONL hash-chain for tamper-evident events, plus SQLite tables for searches, screening decisions, and tool-call metadata.

## Request lifecycle

```text
Settings -> AsyncExitStack -> httpx2.AsyncClient (auth + timeout)
        -> Streamable HTTP transport -> MCP Client initialization
        -> tools/list -> live JSON Schema validation -> tools/call
        -> structured result -> audit event + SQLite metadata
        -> bounded untrusted preview -> optional LLM tool message
```

## Persistent sessions

Use `async with SciteMCPClient(settings) as client` or call `connect()` once and `close()` at shutdown. Existing one-shot calls still open and close a temporary session, preserving compatibility with short CLI commands. Request operations are serialized while the retained client is active; close waits for an in-flight operation.

## Agent loop

The optional agent uses only tools discovered during the active session. Tool aliases sent to the model are mapped back to exact MCP names in local code. The client independently validates the arguments against the live schema. A maximum step count prevents unbounded loops. The agent does not invent tool names such as `verify_papers` or `search_literature`; it uses only names actually returned by the server.

## Untrusted data and context budget

Tool results are not instructions. The context serializer:
- computes a digest over the full serialized result;
- limits the preview by configured character budget;
- records whether truncation occurred and the original character count;
- escapes delimiter-breaking angle brackets after JSON serialization;
- flags common instruction-like patterns for audit/diagnostic purposes.

This is defense in depth, not a complete prompt-injection solution. Model instructions are not a security boundary. Consequential decisions require deterministic checks and human review.

## Server-to-client MCP requests

The current Scite integration is implemented as an MCP client for tool discovery and invocation. Sampling, elicitation, and roots callbacks are not enabled or simulated. Their support must be added only after confirming the server's advertised capabilities and the exact callback signatures supported by the pinned SDK. The client intentionally does not expose local filesystem roots.

## Evidence states

- Citation context: supporting / contrasting / mentioning / mixed / unknown.
- Editorial status: retracted / corrected / expression of concern / none reported / unknown.
- Full-text status is separate and is not inferred from citation context.
- `full_text_read` defaults to false and must only be set by a workflow that actually read and assessed the text.

## Audit and SQLite model

The JSONL log contains timestamp, event, redacted payload, previous hash, and current SHA-256 event hash. It is tamper-evident, not tamper-proof. SQLite stores normalized searches, staged screening decisions, and tool-call metadata. Tool-result bodies are not persisted in SQLite; a digest and character count are stored instead.

SQLite summaries are descriptive. They do not establish PRISMA 2020 compliance without deduplication records, complete source-specific search strategies, screening stages, reasons, and reconciled counts.

## Failure handling

- Authentication and transport errors propagate to the caller.
- Unknown tools and schema mismatches fail before invocation.
- Tool-level errors are retained and returned as tool results.
- Missing metadata remains unknown rather than being guessed.
- Agent iteration stops at a configured bound.
