"""CONN-JENA-MCP-CONNECTOR-CONTENT-R001: the server lists its packaged skills, ontology and prompts by default."""

from __future__ import annotations

import asyncio
import importlib
from pathlib import Path

import pytest
from fastmcp import Client

PACKAGE = "jena_mcp"
ROOT = Path(list(importlib.import_module(PACKAGE).__path__)[0])

pytestmark = pytest.mark.spec("CONN-JENA-MCP-CONNECTOR-CONTENT-R001")


@pytest.fixture(autouse=True)
def _no_outbound_network(monkeypatch):
    import socket

    def refuse(*_args, **_kwargs):
        raise AssertionError("content publication must not contact an external system")

    monkeypatch.setenv("MCP_FLEET_REGISTRATION", "false")
    monkeypatch.setattr(socket.socket, "connect", refuse)


async def _listings():
    from scion_sdk.connector import build_server

    _, server = build_server(
        PACKAGE, command_args=["--transport", "stdio", "--auth-type", "none"]
    )
    async with Client(server) as client:
        resources = {str(r.uri) for r in await client.list_resources()}
        prompts = {p.name for p in await client.list_prompts()}
    return resources, prompts


def test_default_content_surfaces() -> None:
    resources, prompts = asyncio.run(_listings())
    assert list(ROOT.glob("skills/*/SKILL.md"))
    assert any(u.startswith("skill://") for u in resources)
    assert list(ROOT.glob("ontology/*.ttl"))
    assert any(u.startswith("ontology://") for u in resources)
    packaged = [p for p in ROOT.glob("prompts/*.json") if not p.name.startswith("_")]
    assert packaged
    for path in packaged:
        assert path.stem in prompts
