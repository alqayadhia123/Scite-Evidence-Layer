from types import SimpleNamespace

from scite_evidence.agent import SciteResearchAgent
from scite_evidence.audit import AuditLog


class FakeMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none=True):
        return {
            "role": "assistant",
            "content": self.content,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in self.tool_calls
            ],
        }


class FakeLLM:
    def __init__(self):
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    async def create(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            tool_call = SimpleNamespace(
                id="call-1",
                function=SimpleNamespace(
                    name="mcp_tool_0",
                    arguments='{"query":"test query"}',
                ),
            )
            message = FakeMessage(tool_calls=[tool_call])
        else:
            message = FakeMessage(content="Evidence summary.")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeClient:
    def __init__(self):
        self.settings = SimpleNamespace(max_agent_steps=3, max_tool_output_chars=1000)
        self.connected = False
        self.invocations = []

    async def connect(self):
        self.connected = True

    async def close(self):
        self.connected = False

    async def list_tools(self):
        return [{
            "name": "search_literature",
            "description": "Search literature",
            "inputSchema": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        }]

    async def call_tool(self, name, arguments):
        self.invocations.append((name, arguments))
        return {"isError": False, "content": [{"type": "text", "text": "result"}]}


async def test_agent_executes_discovered_tool_and_stops(tmp_path):
    client = FakeClient()
    llm = FakeLLM()
    agent = SciteResearchAgent(
        client,
        AuditLog(tmp_path / "audit.jsonl"),
        model="test-model",
        llm=llm,
    )

    answer = await agent.run("Find relevant evidence.")

    assert answer == "Evidence summary."
    assert client.invocations == [("search_literature", {"query": "test query"})]
    assert llm.calls == 2
    assert client.connected is False
