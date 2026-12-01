"""Authenticated MCP client with reusable sessions and live schema validation.

The official SDK owns MCP initialization, framing, and Streamable HTTP details.
A persistent session is opt-in through connect()/close(); one-shot use remains
supported for CLI calls and short scripts.
"""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any

import httpx2
from jsonschema import ValidationError as SchemaValidationError
from jsonschema import validate
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from .config import Settings


class SciteMCPClient:
    """MCP client supporting persistent lifecycle and safe one-shot sessions."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings.from_env()
        self._stack: AsyncExitStack | None = None
        self._client: Client | None = None
        self._tools_cache: dict[str, dict[str, Any]] | None = None
        self._lifecycle_lock = asyncio.Lock()
        self._request_lock = asyncio.Lock()

    @property
    def connected(self) -> bool:
        return self._client is not None

    async def _open(self, stack: AsyncExitStack) -> Client:
        timeout = httpx2.Timeout(
            self.settings.timeout_seconds,
            read=self.settings.read_timeout_seconds,
        )
        http_client = await stack.enter_async_context(
            httpx2.AsyncClient(
                headers={"Authorization": f"Bearer {self.settings.api_token}"},
                timeout=timeout,
            )
        )
        transport = streamable_http_client(
            self.settings.mcp_url,
            http_client=http_client,
        )
        return await stack.enter_async_context(Client(transport))

    async def connect(self) -> None:
        """Open and retain one initialized MCP session until close() is called."""
        async with self._lifecycle_lock:
            if self._client is not None:
                return
            stack = AsyncExitStack()
            await stack.__aenter__()
            try:
                client = await self._open(stack)
            except BaseException:
                await stack.aclose()
                raise
            self._stack = stack
            self._client = client
            self._tools_cache = None

    async def close(self) -> None:
        """Close the retained transport and HTTP client; safe to call repeatedly."""
        async with self._request_lock:
            async with self._lifecycle_lock:
                stack, self._stack = self._stack, None
                self._client = None
                self._tools_cache = None
                if stack is not None:
                    await stack.aclose()

    async def __aenter__(self) -> SciteMCPClient:
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.close()

    @asynccontextmanager
    async def session(self) -> AsyncIterator[Client]:
        """Yield the persistent client, or create a temporary session if needed."""
        if self._client is not None:
            yield self._client
            return
        async with AsyncExitStack() as stack:
            yield await self._open(stack)

    async def _discover(self, client: Client, *, refresh: bool = False) -> list[dict[str, Any]]:
        if client is self._client and self._tools_cache is not None and not refresh:
            return list(self._tools_cache.values())
        result = await client.list_tools()
        tools = [
            {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.inputSchema,
            }
            for tool in result.tools
        ]
        if client is self._client:
            self._tools_cache = {tool["name"]: tool for tool in tools}
        return tools

    async def list_tools(self) -> list[dict[str, Any]]:
        """Return cached live schemas for a persistent session."""
        async with self._request_lock:
            async with self.session() as client:
                return await self._discover(client)

    async def refresh_tools(self) -> list[dict[str, Any]]:
        """Refresh tool names and schemas from the server for a persistent session."""
        async with self._request_lock:
            async with self.session() as client:
                return await self._discover(client, refresh=True)

    @staticmethod
    def validate_arguments(
        tool_name: str,
        arguments: dict[str, Any],
        schema: dict[str, Any],
    ) -> None:
        """Validate arguments against the exact JSON Schema returned by MCP."""
        if not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a JSON object.")
        if not schema:
            return
        try:
            validate(instance=arguments, schema=schema)
        except SchemaValidationError as exc:
            raise ValueError(
                f"Arguments do not match the live schema for {tool_name}: {exc.message}"
            ) from exc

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

        async with self._request_lock:
            async with self.session() as client:
                tools = await self._discover(client)
                tool = next((item for item in tools if item["name"] == name), None)
                if tool is None:
                    available = ", ".join(sorted(item["name"] for item in tools))
                    raise ValueError(f"Unknown MCP tool {name!r}. Available tools: {available}")

                schema = tool.get("inputSchema") or {}
                if validate_schema:
                    self.validate_arguments(name, arguments, schema)

                result = await client.call_tool(name, arguments)
                if hasattr(result, "model_dump"):
                    return result.model_dump(mode="json", by_alias=True)
                return {"result": str(result)}
