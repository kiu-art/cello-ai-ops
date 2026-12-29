"""Ollama tool-calling loop over the Cello client."""
from __future__ import annotations

import json
from typing import Any

import httpx

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_networks",
            "description": "List the Fabric networks managed by this Cello instance.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_network",
            "description": "Create a new Fabric network with the given name.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "Name for the new network."}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_channels",
            "description": "List the channels inside a network.",
            "parameters": {
                "type": "object",
                "properties": {"network_id": {"type": "string"}},
                "required": ["network_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "node_status",
            "description": "Show the node status for a network.",
            "parameters": {
                "type": "object",
                "properties": {"network_id": {"type": "string"}},
                "required": ["network_id"],
            },
        },
    },
]

SYSTEM_PROMPT = (
    "You are an operations assistant for Hyperledger Cello. "
    "Use the provided tools to inspect or change Fabric networks. "
    "Never invent a network id: list networks first when you need one. "
    "Answer in one or two sentences after the tools return."
)


class Agent:
    def __init__(self, cello: Any, ollama_base_url: str, model: str, max_steps: int = 6) -> None:
        self.cello = cello
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.model = model
        self.max_steps = max_steps

    async def chat(self, message: str, history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(history or [])
        messages.append({"role": "user", "content": message})
        calls: list[dict[str, Any]] = []

        for _ in range(self.max_steps):
            reply = await self._ollama(messages)
            messages.append(reply)

            tool_calls = reply.get("tool_calls") or []
            if not tool_calls:
                return {"reply": reply.get("content", ""), "tool_calls": calls}

            for call in tool_calls:
                name = call["function"]["name"]
                raw_args = call["function"].get("arguments") or {}
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                try:
                    result = await self.cello.call(name, **args)
                    payload = {"ok": True, "result": result}
                except Exception as exc:  # surface the error to the model, do not crash
                    payload = {"ok": False, "error": str(exc)}
                calls.append({"name": name, "arguments": args, "result": payload})
                messages.append({"role": "tool", "name": name, "content": json.dumps(payload)})

        return {"reply": "Stopped after the maximum number of tool steps.", "tool_calls": calls}

    async def _ollama(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {"model": self.model, "messages": messages, "tools": TOOLS, "stream": False}
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(f"{self.ollama_base_url}/api/chat", json=payload)
        response.raise_for_status()
        data = response.json()
        return data.get("message", {})
