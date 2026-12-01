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

    @classmethod
    def from_env(cls) -> "Settings":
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
        return cls(
            mcp_url=url,
            api_token=token,
            timeout_seconds=float(os.getenv("SCITE_TIMEOUT_SECONDS", "45")),
            read_timeout_seconds=float(os.getenv("SCITE_READ_TIMEOUT_SECONDS", "180")),
            audit_path=os.getenv("SCITE_AUDIT_PATH", "artifacts/audit.jsonl"),
        )
