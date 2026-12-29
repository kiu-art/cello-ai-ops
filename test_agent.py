import asyncio
import json

from agent import Agent
from cello import CelloError, MockCelloClient


class FakeOllama(Agent):
    """Agent with the model replaced by a scripted sequence of replies."""

    def __init__(self, script):
        super().__init__(MockCelloClient(), "http://unused", "fake", max_steps=4)
        self.script = list(script)
        self.seen = []

    async def _ollama(self, messages):
        self.seen.append(messages)
        return self.script.pop(0)


def test_tool_call_then_answer():
    script = [
        {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "list_networks", "arguments": {}}}
        ]},
        {"role": "assistant", "content": "You have two networks: demo and sandbox."},
    ]
    result = asyncio.run(FakeOllama(script).chat("what networks do I have?"))
    assert result["tool_calls"][0]["name"] == "list_networks"
    assert result["tool_calls"][0]["result"]["ok"] is True
    assert "demo" in result["reply"]


def test_tool_error_is_returned_to_model():
    script = [
        {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "list_channels", "arguments": {"network_id": "missing"}}}
        ]},
        {"role": "assistant", "content": "That network does not exist."},
    ]
    result = asyncio.run(FakeOllama(script).chat("channels in missing"))
    assert result["tool_calls"][0]["result"]["ok"] is False
    assert "not found" in result["tool_calls"][0]["result"]["error"]


def test_step_limit():
    script = [{"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "list_networks", "arguments": {}}}
    ]} for _ in range(10)]
    result = asyncio.run(FakeOllama(script).chat("loop forever"))
    assert "maximum number of tool steps" in result["reply"]


def test_create_network_changes_state():
    client = MockCelloClient()

    async def run():
        await client.call("create_network", name="from-agent")
        return await client.call("list_networks")

    networks = asyncio.run(run())["networks"]
    assert any(n["name"] == "from-agent" for n in networks)
