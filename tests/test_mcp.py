"""MCP server tests. No running app is needed."""

import asyncio

import pytest

from src.mcp import server


def test_offers_the_expected_tools() -> None:
    tools = asyncio.run(server.server.list_tools())

    assert {t.name for t in tools} == {
        "list_patients", "get_record", "ask_about_patient",
        "send_appointment_update",
        "send_appointment_sms",
    }


def test_refuses_a_remote_address(monkeypatch) -> None:
    monkeypatch.setenv("API_URL", "http://example.com")

    with pytest.raises(ValueError):
        server.base_url()
