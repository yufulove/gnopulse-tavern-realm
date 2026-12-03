"""Pytest Verification Suite for TavernBoard ABCI Inspector & MCP JSON-RPC 2.0 Server."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_and_tx_composer() -> None:
    with TestClient(app) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        r_tx = client.post(
            "/api/compose-tx",
            json={
                "func_name": "PostQuest",
                "args": ["Build Indexer", "Tools", "Spec text", "500"],
                "send_ugnot": 1000000,
                "caller": "g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja",
            },
        )
        assert r_tx.status_code == 200
        body = r_tx.json()
        assert body["adena_do_contract"]["type"] == "/vm.m_call"
        assert body["adena_do_contract"]["value"]["send"] == "1000000ugnot"
        assert "-send \"1000000ugnot\"" in body["gnokey_cli"]


def test_mcp_jsonrpc_protocol_and_tools() -> None:
    with TestClient(app) as client:
        r_init = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert r_init.status_code == 200
        assert r_init.json()["result"]["serverInfo"]["name"] == "tavernboard-gno-mcp"

        r_list = client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = r_list.json()["result"]["tools"]
        tool_names = {t["name"] for t in tools}
        assert {"gno_chain_telemetry", "gno_list_quests", "gno_render_gnoweb", "gno_compose_quest_tx"} <= tool_names

        r_call = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "gno_list_quests", "arguments": {"status_filter": "OPEN"}},
            },
        )
        res = r_call.json()["result"]
        assert res["isError"] is False
        parsed = json.loads(res["content"][0]["text"])
        assert all(q["status"] == "OPEN" for q in parsed["quests"])


def test_live_onyx_abci_qrender_integration() -> None:
    with TestClient(app) as client:
        r_status = client.get("/api/chain-status")
        assert r_status.status_code == 200
        st = r_status.json()
        assert st["chain_id"] == "onyx-1"

        r_qr = client.get("/api/qrender", params={"pkg_path": "gno.land/r/sys/users", "subpath": ""})
        assert r_qr.status_code == 200
        assert "r/sys/users" in r_qr.json()["markdown"]
