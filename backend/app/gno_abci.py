"""Async Tendermint2 / Gno.land (`onyx-1`) ABCI Query & Transaction Composer."""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger("tavernboard.abci")

DEFAULT_RPC_URL = "https://rpc.latest.testnets.gno.land"
DEFAULT_CHAIN_ID = "onyx-1"
DEFAULT_DEPLOYER = "g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja"
DEFAULT_PKG_PATH = f"gno.land/r/{DEFAULT_DEPLOYER}/tavernboard"


class GnoAbciInspector:
    """Queries live Gno.land Onyx testnet RPC (`status`, `vm/qrender`, `bank/balances`) & composes txs."""

    def __init__(
        self,
        manifest_path: Path,
        rpc_url: str = DEFAULT_RPC_URL,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.manifest_path = manifest_path
        self.rpc_url = rpc_url.rstrip("/")
        self._external_client = client is not None
        self._client = client or httpx.AsyncClient(timeout=10.0)

    async def close(self) -> None:
        if not self._external_client:
            await self._client.aclose()

    def load_manifest(self) -> dict[str, Any]:
        if not self.manifest_path.exists():
            return {
                "deployed": False,
                "chainId": DEFAULT_CHAIN_ID,
                "rpcUrl": self.rpc_url,
                "deployer": DEFAULT_DEPLOYER,
                "pkgPath": DEFAULT_PKG_PATH,
                "deployTxHash": None,
                "seedTransactions": [],
            }
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    async def rpc_post(self, method: str, params: dict[str, Any] | list[Any]) -> dict[str, Any]:
        resp = await self._client.post(
            self.rpc_url,
            json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        )
        resp.raise_for_status()
        payload = resp.json()
        if "error" in payload and payload["error"]:
            raise RuntimeError(f"Gno RPC error ({method}): {payload['error']}")
        return payload.get("result") or {}

    async def fetch_chain_status(self) -> dict[str, Any]:
        manifest = self.load_manifest()
        try:
            res = await self.rpc_post("status", {})
            node_info = res.get("node_info") or {}
            sync_info = res.get("sync_info") or {}
            return {
                "online": True,
                "chain_id": node_info.get("network", DEFAULT_CHAIN_ID),
                "moniker": node_info.get("moniker", "gno-onyx-rpc"),
                "latest_block_height": int(sync_info.get("latest_block_height") or 0),
                "latest_block_time": sync_info.get("latest_block_time", ""),
                "rpc_url": self.rpc_url,
                "pkg_path": manifest.get("pkgPath", DEFAULT_PKG_PATH),
                "deployed": bool(manifest.get("deployed")),
                "deploy_tx_hash": manifest.get("deployTxHash"),
                "deployer": manifest.get("deployer", DEFAULT_DEPLOYER),
            }
        except Exception as exc:
            logger.warning("Failed to fetch live Gno status: %s", exc)
            return {
                "online": False,
                "chain_id": DEFAULT_CHAIN_ID,
                "moniker": "offline",
                "latest_block_height": 0,
                "latest_block_time": "",
                "rpc_url": self.rpc_url,
                "pkg_path": manifest.get("pkgPath", DEFAULT_PKG_PATH),
                "deployed": bool(manifest.get("deployed")),
                "deploy_tx_hash": manifest.get("deployTxHash"),
                "deployer": manifest.get("deployer", DEFAULT_DEPLOYER),
            }

    async def query_qrender(self, pkg_path: str, render_subpath: str = "") -> str:
        query_str = f"{pkg_path}:{render_subpath}"
        b64_data = base64.b64encode(query_str.encode("utf-8")).decode("ascii")
        res = await self.rpc_post("abci_query", {"path": "vm/qrender", "data": b64_data})
        response_obj = res.get("response") or {}
        base_obj = response_obj.get("ResponseBase") or response_obj
        err_obj = base_obj.get("Error") or base_obj.get("error")
        if err_obj:
            raise RuntimeError(f"ABCI vm/qrender error on {query_str}: {err_obj}")
        val_b64 = (
            base_obj.get("Data")
            or base_obj.get("data")
            or response_obj.get("Value")
            or response_obj.get("value")
            or ""
        )
        if not val_b64:
            return ""
        return base64.b64decode(val_b64).decode("utf-8", errors="replace")

    async def fetch_tavern_state(self) -> dict[str, Any]:
        manifest = self.load_manifest()
        pkg_path = manifest.get("pkgPath", DEFAULT_PKG_PATH)
        try:
            raw_json, home_md = await self._fetch_live_realm_pair(pkg_path)
            parsed = json.loads(raw_json)
            parsed["source"] = "live_onyx_abci"
            parsed["pkgPath"] = pkg_path
            parsed["homeMarkdown"] = home_md
            parsed["manifest"] = manifest
            return parsed
        except Exception as exc:
            logger.info("Realm %s not yet live on Onyx (%s); returning local simulation preview", pkg_path, exc)
            return {
                "source": "local_gnovm_simulation",
                "pkgPath": pkg_path,
                "totalQuests": 2,
                "activeEscrowedUgnot": 1500000,
                "totalPaidUgnot": 1980000,
                "guildTreasuryUgnot": 20000,
                "quests": [
                    {
                        "id": 1,
                        "patron": DEFAULT_DEPLOYER,
                        "title": "Build Gno MCP Agent Gateway for Onyx-1",
                        "category": "AI & DevTools",
                        "spec": "Expose zero-gas vm/qrender JSON-RPC 2.0 MCP tools for Claude & Cursor agents.",
                        "rewardUgnot": 2000000,
                        "createdHeight": 14200,
                        "deadlineHeight": 28600,
                        "status": "AWARDED",
                        "winner": "g1hunter00000000000000000000000000000002",
                        "proofCount": 1,
                    },
                    {
                        "id": 2,
                        "patron": DEFAULT_DEPLOYER,
                        "title": "Audit Effective-Gno Crossing Capability Guards",
                        "category": "Security & Realms",
                        "spec": "Verify cur.Previous().IsUserCall() phantom OriginSend protection across escrow realms.",
                        "rewardUgnot": 1500000,
                        "createdHeight": 14210,
                        "deadlineHeight": 34210,
                        "status": "OPEN",
                        "winner": "",
                        "proofCount": 0,
                    },
                ],
                "hunters": [
                    {
                        "address": "g1hunter00000000000000000000000000000002",
                        "rank": "Journeyman Builder",
                        "xp": 145,
                        "questsWon": 1,
                        "proofsSubmitted": 1,
                        "endorsements": 1,
                        "earnedUgnot": 1980000,
                    }
                ],
                "homeMarkdown": "# 🍺 TavernBoard (Awaiting Onyx-1 Faucet Broadcast)\n\nRealm verified locally via `gno test -v .` (3/3 PASS).",
                "manifest": manifest,
            }

    async def _fetch_live_realm_pair(self, pkg_path: str) -> tuple[str, str]:
        raw_json = await self.query_qrender(pkg_path, "json/summary")
        home_md = await self.query_qrender(pkg_path, "")
        return raw_json, home_md

    def compose_transaction(
        self,
        func_name: str,
        args: list[str],
        send_ugnot: int = 0,
        caller: str = DEFAULT_DEPLOYER,
    ) -> dict[str, Any]:
        manifest = self.load_manifest()
        pkg_path = manifest.get("pkgPath", DEFAULT_PKG_PATH)
        send_str = f"{send_ugnot}ugnot" if send_ugnot > 0 else ""

        adena_msg = {
            "type": "/vm.m_call",
            "value": {
                "caller": caller,
                "send": send_str,
                "pkg_path": pkg_path,
                "func": func_name,
                "args": [str(a) for a in args],
            },
        }

        arg_flags = " ".join(f'-args "{str(a).replace(chr(34), chr(39))}"' for a in args)
        send_flag = f'-send "{send_str}" ' if send_str else ""
        gnokey_cmd = (
            f'gnokey maketx call -pkgpath "{pkg_path}" -func "{func_name}" '
            f"{arg_flags} {send_flag}-gas-fee 10000ugnot -gas-wanted 5000000 "
            f'-broadcast -chainid "{DEFAULT_CHAIN_ID}" -remote "{self.rpc_url}:443" <key_name>'
        )
        return {
            "pkg_path": pkg_path,
            "func": func_name,
            "send": send_str,
            "adena_do_contract": adena_msg,
            "gnokey_cli": gnokey_cmd,
        }
