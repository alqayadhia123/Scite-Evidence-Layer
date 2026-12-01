# MCP Tool Discovery and Safe Invocation

Scite's tool catalog can evolve and may vary with account entitlement. The live MCP server is authoritative.

## Discover

Run:

```bash
scite-evidence list-tools
```

For each tool, inspect:
- exact name;
- description and side effects;
- required and optional input fields;
- field types, enumerations, and nested objects;
- pagination and result-limit parameters;
- whether the tool creates or mutates a collection/library item.

## Validate

The client re-reads the current tool list before each call and validates the argument object against the discovered JSON Schema. If the tool is absent or arguments fail validation, the request is rejected before tool execution.

## Invoke

Only call a tool after reviewing its schema and understanding whether it is read-only or mutating. Begin live integration with a low-cost, read-only search/lookup. Mutating operations such as creating collections or notes should be used only after their live schema and intended effect are confirmed.

## Preserve provenance

Keep the exact query, tool name, timestamp, and result provenance. Do not claim that a tool performed an action merely because a prompt requested it; require a successful tool result.
