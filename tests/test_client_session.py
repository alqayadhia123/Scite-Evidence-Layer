from types import SimpleNamespace

import pytest

from scite_evidence.client import SciteMCPClient
from scite_evidence.config import Settings


class FakeMCPClient:
    def __init__(self):
        self.list_calls = 0
        self.tool_calls = []
        self.close_calls = 0

    async def list_tools(self):
        self.list_calls += 1
        return SimpleNamespace(
            tools=[
                SimpleNamespace(
                    name="search",
                    description="Search records",
                    inputSchema={
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                        "additionalProperties": False,
                    },
                )
            ]
        )

    async def call_tool(self, name, arguments):
        self.tool_calls.append((name, arguments))

        class Result:
            def model_dump(self, **kwargs):
                return {"isError": False, "content": [{"type": "text", "text": "ok"}]}

        return Result()

    async def aclose(self):
        self.close_calls += 1


@pytest.mark.asyncio
async def test_persistent_session_reuses_discovery_and_closes_once():
    settings = Settings(mcp_url="https://example.test/mcp", api_token="test-token")
    client = SciteMCPClient(settings)
    fake = FakeMCPClient()

    async def fake_open(stack):
        stack.push_async_callback(fake.aclose)
        return fake

    client._open = fake_open

    await client.connect()
    assert client.connected is True
    first = await client.list_tools()
    second = await client.list_tools()
    assert first == second
    assert fake.list_calls == 1

    result = await client.call_tool("search", {"query": "adolescent health"})
    assert result["isError"] is False
    assert fake.list_calls == 1
    assert fake.tool_calls == [("search", {"query": "adolescent health"})]

    await client.close()
    await client.close()
    assert client.connected is False
    assert fake.close_calls == 1


@pytest.mark.asyncio
async def test_persistent_session_rejects_schema_mismatch_before_call():
    settings = Settings(mcp_url="https://example.test/mcp", api_token="test-token")
    client = SciteMCPClient(settings)
    fake = FakeMCPClient()

    async def fake_open(stack):
        stack.push_async_callback(fake.aclose)
        return fake

    client._open = fake_open
    await client.connect()
    try:
        with pytest.raises(ValueError, match="live schema"):
            await client.call_tool("search", {"unexpected": "field"})
        assert fake.tool_calls == []
    finally:
        await client.close()



def _schema_response():
    return SimpleNamespace(
        tools=[
            SimpleNamespace(
                name="search",
                description="Strict search",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "minLength": 1},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 50},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            )
        ]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "arguments",
    [
        {"query": ""},
        {"query": "cancer screening", "unexpected_field": True},
        {"query": "cancer screening", "limit": 999},
        {"query": "cancer screening", "limit": "10"},
    ],
)
async def test_invalid_schema_arguments_are_rejected_before_side_effect(arguments):
    client = SciteMCPClient(
        Settings(mcp_url="https://example.test/mcp", api_token="test-token")
    )
    fake = FakeMCPClient()

    async def fake_open(stack):
        stack.push_async_callback(fake.aclose)
        return fake

    async def strict_tools():
        return _schema_response()

    client._open = fake_open
    fake.list_tools = strict_tools
    await client.connect()
    try:
        with pytest.raises(ValueError, match="live schema"):
            await client.call_tool("search", arguments)
        assert fake.tool_calls == []
        assert client.connected is True
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_unknown_tool_is_rejected_without_calling_server_tool():
    client = SciteMCPClient(
        Settings(mcp_url="https://example.test/mcp", api_token="test-token")
    )
    fake = FakeMCPClient()

    async def fake_open(stack):
        stack.push_async_callback(fake.aclose)
        return fake

    async def no_tools():
        return SimpleNamespace(tools=[])

    client._open = fake_open
    fake.list_tools = no_tools
    await client.connect()
    try:
        with pytest.raises(ValueError, match="Unknown MCP tool"):
            await client.call_tool("unknown_tool", {"query": "anything"})
        assert fake.tool_calls == []
        assert client.connected is True
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_tool_transport_failure_does_not_close_persistent_session():
    client = SciteMCPClient(
        Settings(mcp_url="https://example.test/mcp", api_token="test-token")
    )
    fake = FakeMCPClient()

    async def fake_open(stack):
        stack.push_async_callback(fake.aclose)
        return fake

    client._open = fake_open
    await client.connect()

    async def fail_call(name, arguments):
        raise RuntimeError("remote transport failure")

    fake.call_tool = fail_call
    try:
        with pytest.raises(RuntimeError, match="remote transport failure"):
            await client.call_tool("search", {"query": "valid query"})
        assert client.connected is True
        assert len(await client.list_tools()) == 1
        assert fake.close_calls == 0
    finally:
        await client.close()
    assert fake.close_calls == 1
