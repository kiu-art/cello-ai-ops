# cello-ai-ops

A small natural-language operations layer for Hyperledger Cello: ask for a Cello
action in plain English, a local Ollama model decides which tool to call, the tool
calls Cello's REST API, and the model explains the result.

Built as a contribution demo for the LFX Mentorship project "AI-powered operation
agent with chatbot interface" (Hyperledger Cello, Term 1 2027).

## Why it exists

Cello exposes a REST API for the full Fabric network lifecycle, but operating it
means knowing which endpoint to call and in what order. This repo wraps four of
those operations as LLM tools so an operator can type "list my networks" or
"create a network called demo" instead of assembling the API call.

## What is here

- `cello.py` - a thin async client for the Cello REST API. Four operations:
  list networks, create a network, list channels in a network, get node status.
- `agent.py` - tool schemas plus the Ollama tool-calling loop. The model picks
  a tool, the loop runs it, the result goes back to the model, and the loop stops
  when the model answers in text or hits a step limit.
- `main.py` - FastAPI service. `POST /chat` takes a message and returns the
  reply plus the tool calls that were made.
- `test_agent.py` - the loop tested against a fake Ollama and a fake Cello,
  so it runs with no model and no network.

## Endpoint paths

The Cello endpoint paths in `cello.py` follow the v1 REST surface
(`/api/v1/networks`, `/api/v1/networks/{id}/channels`, ...). Cello deployments
differ by version, so check them against your own instance before pointing this at
a real environment. Every path is in one mapping at the top of the file for that
reason.

## Run it

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        # fill in CELLO_BASE_URL and CELLO_API_KEY
    uvicorn main:app --reload

With no Cello instance available, run in mock mode:

    CELLO_MOCK=1 uvicorn main:app --reload
    curl -s localhost:8000/chat -H 'content-type: application/json' \
      -d '{"message":"list my networks"}'

## Test

    python -m pytest -q

The tests use a fake Ollama and a fake Cello client, so they need no model, no
network and no Cello instance.

## Next steps

- Streaming responses instead of a single reply.
- A chat panel in Cello's React dashboard, which is the second half of the LFX project.
- More tools: chaincode lifecycle, node approve/delete, channel join.
