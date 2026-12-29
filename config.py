import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    cello_base_url: str
    cello_api_key: str
    cello_mock: bool
    ollama_base_url: str
    ollama_model: str
    max_tool_steps: int


def load_settings() -> Settings:
    return Settings(
        cello_base_url=os.getenv("CELLO_BASE_URL", "http://localhost:8080").rstrip("/"),
        cello_api_key=os.getenv("CELLO_API_KEY", ""),
        cello_mock=os.getenv("CELLO_MOCK", "0") == "1",
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
        max_tool_steps=int(os.getenv("MAX_TOOL_STEPS", "6")),
    )
