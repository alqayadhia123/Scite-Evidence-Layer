# Scite Evidence Layer

**A reproducible, schema-driven evidence workflow for Scite MCP.**

[![CI](https://github.com/alqayadhia123/Scite-Evidence-Layer/actions/workflows/ci.yml/badge.svg)](https://github.com/alqayadhia123/Scite-Evidence-Layer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/Protocol-MCP%20Streamable%20HTTP-purple)](https://modelcontextprotocol.io/)

English | [العربية](docs/README.ar.md)

Scite Evidence Layer is a research-engineering toolkit that connects to the Scite MCP server, discovers the tools and schemas actually exposed to the authenticated account, validates tool arguments, and records an auditable trace of research actions and screening decisions.

> **Honest status:** this repository is an integration client and evidence-workflow framework. It does not claim that a live Scite call, account entitlement, paper full-text read, or scientific conclusion has been verified until the corresponding live operation and evidence are captured.

## Core principles

- **Discover, don't guess:** tool names and JSON Schemas come from the live MCP `tools/list` response. No assumed `verify_papers`, `check_claim`, or collection API names.
- **Use the official transport:** MCP Streamable HTTP through the official Python SDK, not a hand-crafted one-shot JSON-RPC POST.
- **Validate before invocation:** reject unknown tools and validate arguments against the discovered input schema.
- **Preserve uncertainty:** missing fields and empty search results remain unknown; they are not converted into proof of fabrication, absence of retraction, or lack of evidence.
- **Evidence ≠ truth:** citation contexts and tallies are signals for appraisal, not causal proof or a substitute for study-level critical assessment.
- **Auditable workflow:** append-only JSONL event log with a SHA-256 hash chain, plus a normalized SQLite store for searches, screening decisions, and tool-call metadata.
- **Bounded agent context:** tool results passed to the optional LLM agent are size-limited, hashed, and explicitly delimited as untrusted retrieved data.
- **Bounded orchestration:** the optional agent uses only live-discovered tools and enforces a maximum tool-call round count.
- **Secrets stay out of Git:** credentials are supplied through environment variables or Kaggle Secrets.

## Architecture

```text
Research question / claim
          |
          v
  EvidenceWorkflow
    |       |       |
    v       v       v
 Sentinel Synthesizer Auditor
    |       |       |
    +-------+-------+
            |
            v
   Scite MCP Streamable HTTP
            |
            v
 tools/list -> schema validation -> tools/call
            |
            v
 normalized results + audit trail
```

## Repository map

```text
.
├── src/scite_evidence/
│   ├── client.py          # MCP transport, discovery, schema validation
│   ├── audit.py           # append-only hash-chained audit log
│   ├── records.py         # conservative evidence and screening models
│   ├── research_store.py  # normalized SQLite research event store
│   ├── security.py        # bounded untrusted tool-result serialization
│   ├── agent.py           # optional asynchronous OpenAI tool-calling loop
│   └── workflows.py       # Sentinel / Synthesizer / Auditor primitives
├── notebooks/
│   └── kaggle_demo.ipynb  # Kaggle-ready connection and discovery walkthrough
├── docs/
│   ├── README.ar.md
│   ├── ARCHITECTURE.md
│   ├── RESEARCH_PROTOCOL.md
│   ├── SECURITY.md
│   └── VALIDATION.md
├── skills/
│   ├── sentinel/SKILL.md
│   ├── synthesizer/SKILL.md
│   └── auditor/SKILL.md
├── tests/
├── .github/workflows/ci.yml
├── .env.example
└── pyproject.toml
```

## 1. Requirements

- Python 3.11 or newer.
- A Scite account with MCP access (Scite's MCP page currently describes paid-plan or trial access).
- A Scite-issued bearer token for direct Python access, or use Scite OAuth through a supported MCP host.
- Network access to `https://api.scite.ai/mcp`.

See [Scite MCP setup](https://scite.ai/mcp) and [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).

## 2. Local installation

```bash
git clone https://github.com/alqayadhia123/Scite-Evidence-Layer.git
cd Scite-Evidence-Layer
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
# Optional: install OpenAI tool-calling agent support
pip install -e ".[agent]"
cp .env.example .env
```

Set the token in `.env` (never commit it):

```dotenv
SCITE_MCP_URL=https://api.scite.ai/mcp
SCITE_API_TOKEN=replace_with_your_scite_token
SCITE_TIMEOUT_SECONDS=45
SCITE_READ_TIMEOUT_SECONDS=180
SCITE_AUDIT_PATH=artifacts/audit.jsonl
SCITE_RESEARCH_DB_PATH=artifacts/research.sqlite3
SCITE_MAX_TOOL_OUTPUT_CHARS=12000
SCITE_MAX_AGENT_STEPS=8
# Optional agent only
OPENAI_API_KEY=replace_with_your_openai_key
OPENAI_MODEL=gpt-4o
```

Discover live tools and their input schemas:

```bash
scite-evidence list-tools
```

Inspect the JSON output before invoking anything. Then call a tool using its **exact** discovered name and schema:

```bash
scite-evidence call-tool ACTUAL_TOOL_NAME --arguments '{"actual":"schema"}'
```

The CLI intentionally does not ship hard-coded Scite tool names or invented argument payloads.

## 3. Kaggle

1. Open `notebooks/kaggle_demo.ipynb` in Kaggle.
2. Add a Kaggle Secret named `SCITE_API_TOKEN`.
3. Enable Internet if your notebook environment and competition rules permit it.
4. Run the notebook cells in order.
5. Review the discovered tool schemas before enabling the optional tool-call cell.

The notebook never prints the token. Do not paste secrets into notebook cells, outputs, datasets, or Git.

## 4. Persistent MCP session and optional research agent

Use the client as an async context manager when multiple tool operations should share one initialized transport/session:

```python
async with SciteMCPClient(settings) as client:
    tools = await client.list_tools()
    # Invoke only after inspecting the live inputSchema.
```

The default one-shot methods remain supported. The optional LLM loop is installed separately with `pip install -e ".[agent]"`; it maps discovered MCP tools to model tool calls, validates arguments through the client, and bounds returned context. The agent independently enforces model iterations (`max_iterations`, with legacy `max_steps` retained), total MCP invocations (`max_tool_calls`), and cumulative failures (`max_tool_failures`). Transient `TimeoutError` and `ConnectionError` failures receive only the configured bounded retries (`max_tool_retries`); schema/argument errors are not retried. Stop reasons and per-attempt argument hashes are recorded in the hash-chained audit log and SQLite event store. Constructor defaults are conservative: tool calls default to the iteration limit, failures to 3, and transient retries to 1.

## 5. Structured research records

`ResearchStore` stores search events, staged screening decisions, and tool-call metadata in SQLite. The JSONL hash-chain remains the tamper-evident event log; SQLite is the queryable research index. Tool-result bodies are not stored in SQLite, only digests and lengths. Use `scite-evidence research-summary` to inspect recorded counts.

The summary is not a PRISMA 2020 flow diagram by itself. Deduplication, source-specific search strategies, stage transitions, and reconciliation must be documented in the review protocol.

## 6. Tests and quality gates

```bash
pytest -q
ruff check .
ruff format .
ruff format --check .
```

The default test suite is offline and does not consume Scite API usage. A green CI badge proves only that the repository's offline checks passed; it does not prove live authentication or the correctness of scientific findings.

## 7. Research workflow

1. **Sentinel:** discover available verification/search tools; verify identifiers and editorial notices only when returned by the service.
2. **Synthesizer:** separate supporting, contrasting, mentioning, and indeterminate citation contexts; inspect methods, population, outcomes, and limitations before synthesis.
3. **Auditor:** record search strategy, candidate sources, inclusion/exclusion/pending decisions, reasons, and the distinction between metadata inspection and full-text reading.

See [Research Protocol](docs/RESEARCH_PROTOCOL.md) for operational criteria and reporting boundaries.

## 8. Security

Read [Security](docs/SECURITY.md). The client:
- requires HTTPS by default;
- never writes the bearer token into audit events;
- validates requested tool names and input schemas;
- treats retrieved text as untrusted data;
- does not execute code or instructions found in retrieved papers or tool output.

## 9. Current limitations

- Live Scite access has not been tested by CI; it requires your own valid token and entitled account.
- Scite tool names and schemas can change. Runtime discovery is authoritative.
- Server-to-client MCP requests such as sampling, elicitation, or roots are not enabled by default. Add callbacks only after confirming the Scite server capability and the exact callback API of the pinned SDK; local filesystem roots are intentionally not exposed.
- Prompt-injection detection is heuristic. Delimiting and context limits reduce exposure but do not replace authorization, tool allow-lists, and human review for consequential decisions.
- The framework does not independently fetch or parse publisher full text unless a discovered Scite tool provides that content.
- It does not claim formal PRISMA compliance automatically. A PRISMA flow requires documented databases, complete search strategies, deduplication, screening stages, and counts.
- No research result should be described as "read in full" unless the workflow actually accessed and assessed the full text.

## References

- [Scite MCP](https://scite.ai/mcp)
- [Scite AI Skills repository](https://github.com/scitedotai/scite-ai-skills)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP Streamable HTTP specification](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports#streamable-http)

## License

MIT. See [LICENSE](LICENSE).
