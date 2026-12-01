"""Authenticated Scite MCP client using the official Python SDK.

The SDK owns MCP framing, initialization/negotiation, and Streamable HTTP.
The HTTP client is supplied explicitly so Authorization headers and timeouts
are configured in the supported layer (not as deprecated transport kwargs).
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2
from jsonschema import ValidationError as SchemaValidationError
from jsonschema import validate
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from .config import Settings


class SciteMCPClient:
    """Short-lived async MCP sessions with runtime tool/schema discovery."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings.from_env()

    @asynccontextmanager
    async def session(self) -> AsyncIterator[Client]:
        timeout = httpx2.Timeout(
            self.settings.timeout_seconds,
            read=self.settings.read_timeout_seconds,
        )
        async with httpx2.AsyncClient(
            headers={"Authorization": f"Bearer {self.settings.api_token}"},
            timeout=timeout,
        ) as http_client:
            transport = streamable_http_client(
                self.settings.mcp_url,
                http_client=http_client,
            )
            async with Client(transport) as client:
                yield client

    async def list_tools(self) -> list[dict[str, Any]]:
        async with self.session() as client:
            result = await client.list_tools()
            return [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.inputSchema,
                }
                for tool in result.tools
            ]

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        validate_schema: bool = True,
    ) -> dict[str, Any]:
        if not name or not name.strip():
            raise ValueError("Tool name must be a non-empty string.")
        if not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a JSON object.")

        async with self.session() as client:
            tools_result = await client.list_tools()
            tool = next((item for item in tools_result.tools if item.name == name), None)
            if tool is None:
                available = ", ".join(sorted(item.name for item in tools_result.tools))
                raise ValueError(f"Unknown MCP tool {name!r}. Available tools: {available}")

            schema = tool.inputSchema or {}
            if validate_schema and schema:
                try:
                    validate(instance=arguments, schema=schema)
                except SchemaValidationError as exc:
                    raise ValueError(
                        f"Arguments do not match the live schema for {name}: {exc.message}"
                    ) from exc

            result = await client.call_tool(name, arguments)
            if hasattr(result, "model_dump"):
                return result.model_dump(mode="json", by_alias=True)
            return {"result": str(result)}
