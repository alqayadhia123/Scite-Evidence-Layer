"""Command line interface for Scite MCP discovery and explicit tool calls."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from dotenv import load_dotenv

from .audit import AuditLog
from .client import SciteMCPClient
from .config import Settings
from .research_store import ResearchStore
from .workflows import EvidenceWorkflow


async def _run(args: argparse.Namespace) -> int:
    if args.command in {"verify-audit", "research-summary"}:
        load_dotenv()
        if args.command == "verify-audit":
            audit_path = os.getenv("SCITE_AUDIT_PATH", "artifacts/audit.jsonl")
            result = AuditLog(audit_path).verify()
        else:
            db_path = os.getenv("SCITE_RESEARCH_DB_PATH", "artifacts/research.sqlite3")
            result = ResearchStore(db_path).prisma_summary()
    else:
        settings = Settings.from_env()
        workflow = EvidenceWorkflow(
            SciteMCPClient(settings),
            AuditLog(settings.audit_path),
            ResearchStore(settings.research_db_path),
        )
        if args.command == "list-tools":
            result = await workflow.discover_tools()
        elif args.command == "call-tool":
            try:
                arguments = json.loads(args.arguments)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Invalid JSON in --arguments: {exc}") from exc
            if not isinstance(arguments, dict):
                raise SystemExit("--arguments must decode to a JSON object.")
            result = await workflow.invoke(args.name, arguments)
        else:
            raise SystemExit("Unknown command")

    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="scite-evidence")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list-tools", help="Initialize MCP and discover live tool schemas")
    call = commands.add_parser("call-tool", help="Call a discovered tool with schema validation")
    call.add_argument("name", help="Exact tool name from list-tools")
    call.add_argument("--arguments", default="{}", help="JSON object matching live inputSchema")
    commands.add_parser("verify-audit", help="Verify local audit chain without Scite credentials")
    commands.add_parser(
        "research-summary",
        help="Show structured SQLite screening and search counts",
    )
    try:
        raise SystemExit(asyncio.run(_run(parser.parse_args())))
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        raise SystemExit(130) from None


if __name__ == "__main__":
    main()
