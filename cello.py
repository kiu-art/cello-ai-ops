"""Thin async client for the Hyperledger Cello REST API.

Only four operations are wrapped, which is enough to show the pattern. The paths
live in ENDPOINTS so they can be corrected for a given Cello version without
touching the rest of the code.
"""
from __future__ import annotations

from typing import Any, Protocol

import httpx

ENDPOINTS = {
    "list_networks": ("GET", "/api/v1/networks"),
    "create_network": ("POST", "/api/v1/networks"),
    "list_channels": ("GET", "/api/v1/networks/{network_id}/channels"),
    "node_status": ("GET", "/api/v1/networks/{network_id}/nodes"),
}

MOCK_NETWORKS = [
    {"id": "net-1", "name": "demo", "status": "running", "channels": ["mychannel"]},
    {"id": "net-2", "name": "sandbox", "status": "stopped", "channels": []},
]


class CelloError(RuntimeError):
    """Raised when Cello answers with a non-2xx status."""


class CelloClient(Protocol):
    async def call(self, operation: str, **params: Any) -> Any: ...


class HttpCelloClient:
    def __init__(self, base_url: str, api_key: str = "", timeout: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    async def call(self, operation: str, **params: Any) -> Any:
        if operation not in ENDPOINTS:
            raise CelloError(f"unknown operation: {operation}")
        method, path = ENDPOINTS[operation]
        url = self.base_url + path.format(**params)
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        body = {k: v for k, v in params.items() if k not in _path_params(path)}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.request(method, url, headers=headers, json=body or None)

        if response.status_code >= 400:
            raise CelloError(f"{operation} failed: {response.status_code} {response.text[:300]}")
        if not response.content:
            return {"ok": True}
        return response.json()


class MockCelloClient:
    """Deterministic stand-in so the demo and the tests run without Cello."""

    def __init__(self) -> None:
        self.networks = [dict(n) for n in MOCK_NETWORKS]

    async def call(self, operation: str, **params: Any) -> Any:
        if operation == "list_networks":
            return {"networks": self.networks}
        if operation == "create_network":
            name = params.get("name", "unnamed")
            network = {"id": f"net-{len(self.networks) + 1}", "name": name, "status": "created", "channels": []}
            self.networks.append(network)
            return network
        if operation == "list_channels":
            network_id = params.get("network_id")
            for network in self.networks:
                if network["id"] == network_id:
                    return {"channels": network["channels"]}
            raise CelloError(f"network not found: {network_id}")
        if operation == "node_status":
            network_id = params.get("network_id")
            return {"network_id": network_id, "nodes": [{"name": "peer0", "status": "running"}]}
        raise CelloError(f"unknown operation: {operation}")


def _path_params(path: str) -> set[str]:
    import re

    return set(re.findall(r"{(\w+)}", path))
