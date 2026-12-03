"""Standards-Compliant Model Context Protocol (MCP JSON-RPC 2.0) Gateway for TavernBoard on Gno.land."""

from __future__ import annotations

import json
from typing import Any

from backend.app.gno_abci import GnoAbciInspector

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "gno_chain_telemetry",
        "description": "Fetch live Gno.land Onyx-1 block height, chain ID, RPC health, and TavernBoard Realm deployment metadata.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gno_list_quests",
        "description": "Query TavernBoard's on-chain quests and hunter leaderboard via zero-gas ABCI vm/qrender (`json/summary`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status_filter": {
                    "type": "string",
                    "description": "Optional status filter: OPEN, AWARDED, or RECLAIMED",
                }
            },
        },
    },
    {
        "name": "gno_render_gnoweb",
        "description": "Evaluate `Render(path)` on any live Gno.land realm (defaults to TavernBoard, or pass e.g. `gno.land/r/sys/users`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pkg_path": {"type": "string", "description": "Full Gno realm package path"},
                "subpath": {"type": "string", "description": "Render subpath, e.g. '', 'quest/1', 'json/summary'"},
            },
        },
    },
    {
        "name": "gno_compose_quest_tx",
        "description": "Compose ready-to-sign Adena Wallet `/vm.m_call` JSON and `gnokey maketx call` CLI command for TavernBoard.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "func_name": {
                    "type": "string",
                    "enum": ["PostQuest", "SubmitProof", "EndorseProof", "ApproveQuest", "ReclaimExpiredQuest"],
                },
                "args": {"type": "array", "items": {"type": "string"}},
                "send_ugnot": {"type": "integer", "default": 0},
            },
            "required": ["func_name", "args"],
        },
    },
]


async def handle_mcp_jsonrpc(inspector: GnoAbciInspector, req: dict[str, Any]) -> dict[str, Any]:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "tavernboard-gno-mcp", "version": "1.0.0"},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            if name == "gno_chain_telemetry":
                data = await inspector.fetch_chain_status()
            elif name == "gno_list_quests":
                state = await inspector.fetch_tavern_state()
                sf = (arguments.get("status_filter") or "").strip().upper()
                quests = state.get("quests", [])
                if sf:
                    quests = [q for q in quests if q.get("status") == sf]
                data = {
                    "source": state.get("source"),
                    "pkgPath": state.get("pkgPath"),
                    "activeEscrowedUgnot": state.get("activeEscrowedUgnot"),
                    "totalPaidUgnot": state.get("totalPaidUgnot"),
                    "quests": quests,
                    "hunters": state.get("hunters", []),
                }
            elif name == "gno_render_gnoweb":
                manifest = inspector.load_manifest()
                pkg_path = arguments.get("pkg_path") or manifest.get("pkgPath")
                subpath = arguments.get("subpath", "")
                md = await inspector.query_qrender(pkg_path, subpath)
                data = {"pkg_path": pkg_path, "subpath": subpath, "markdown": md}
            elif name == "gno_compose_quest_tx":
                data = inspector.compose_transaction(
                    func_name=arguments["func_name"],
                    args=[str(x) for x in arguments.get("args", [])],
                    send_ugnot=int(arguments.get("send_ugnot") or 0),
                )
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown MCP tool: {name}"},
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Tool execution error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Unsupported JSON-RPC method: {method}"},
    }
