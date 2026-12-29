"""FastAPI service exposing the Cello operations agent."""
from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agent import Agent
from cello import HttpCelloClient, MockCelloClient
from config import load_settings

settings = load_settings()

cello = MockCelloClient() if settings.cello_mock else HttpCelloClient(
    settings.cello_base_url, settings.cello_api_key
)
agent = Agent(cello, settings.ollama_base_url, settings.ollama_model, settings.max_tool_steps)

app = FastAPI(title="cello-ai-ops", version="0.1.0")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[dict] = Field(default_factory=list)


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "mock": settings.cello_mock, "model": settings.ollama_model}


@app.post("/chat")
async def chat(request: ChatRequest) -> dict:
    return await agent.chat(request.message, request.history)
