"""Environment-backed configuration with safe defaults."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Settings:
    mcp_url: str
    api_token: str
    timeout_seconds: float = 45.0
    read_timeout_seconds: float = 180.0
    audit_path: str = "artifacts/audit.jsonl"
    research_db_path: str = "artifacts/research.sqlite3"
    max_tool_output_chars: int = 12_000
    max_agent_steps: int = 8

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv()
        url = os.getenv("SCITE_MCP_URL", "https://api.scite.ai/mcp").strip()
        token = os.getenv("SCITE_API_TOKEN", "").strip()
        if not url.startswith("https://"):
            raise ValueError("SCITE_MCP_URL must use HTTPS.")
        if not token:
            raise ValueError(
                "SCITE_API_TOKEN is missing. Set it in the environment, .env, "
                "or Kaggle Secrets. Never commit credentials."
            )
        timeout = float(os.getenv("SCITE_TIMEOUT_SECONDS", "45"))
        read_timeout = float(os.getenv("SCITE_READ_TIMEOUT_SECONDS", "180"))
        output_limit = int(os.getenv("SCITE_MAX_TOOL_OUTPUT_CHARS", "12000"))
        agent_steps = int(os.getenv("SCITE_MAX_AGENT_STEPS", "8"))
        if min(timeout, read_timeout, output_limit, agent_steps) <= 0:
            raise ValueError("Timeouts, output limits, and agent step limits must be positive.")
        return cls(
            mcp_url=url,
            api_token=token,
            timeout_seconds=timeout,
            read_timeout_seconds=read_timeout,
            audit_path=os.getenv("SCITE_AUDIT_PATH", "artifacts/audit.jsonl"),
            research_db_path=os.getenv("SCITE_RESEARCH_DB_PATH", "artifacts/research.sqlite3"),
            max_tool_output_chars=output_limit,
            max_agent_steps=agent_steps,
        )
