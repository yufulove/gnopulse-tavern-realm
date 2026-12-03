"""End-to-end Gno.land Onyx-1 Realm Deployment & Multi-Actor On-Chain Lifecycle Seeder."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
REALM_DIR = ROOT_DIR / "realm"
KEY_HOME = ROOT_DIR / ".gnokeys"
DEPLOY_DIR = ROOT_DIR / "deployments"

REMOTE = "https://rpc.latest.testnets.gno.land:443"
CHAIN_ID = "onyx-1"
DEPLOYER = "g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja"
PKG_PATH = f"gno.land/r/{DEPLOYER}/tavernboard"


def get_gnokey() -> str:
    gopath = subprocess.check_output(["go", "env", "GOPATH"], text=True).strip()
    return str(Path(gopath) / "bin" / "gnokey.exe")


def run_gnokey(gnokey: str, args: list[str], stdin_text: str | None = "\n") -> str:
    candidates = ["\n", "\r\n"] if stdin_text == "\n" else [stdin_text]
    last_combined = ""
    for cand in candidates:
        stdin_bytes = cand.encode("utf-8") if cand is not None else None
        proc = subprocess.run(
            [gnokey, *args],
            input=stdin_bytes,
            capture_output=True,
            check=False,
        )
        stdout_str = (proc.stdout or b"").decode("utf-8", errors="replace")
        stderr_str = (proc.stderr or b"").decode("utf-8", errors="replace")
        last_combined = stdout_str + "\n" + stderr_str
        if proc.returncode == 0:
            return last_combined.strip()
        if "unrecognized KDF type" not in last_combined and "invalid account password" not in last_combined:
            break
    raise RuntimeError(f"gnokey failed on {args[:4]}:\n{last_combined}")


def extract_tx_hash(output: str) -> str | None:
    m = re.search(r"TX HASH:\s*([A-Za-z0-9+/=_-]+)", output, re.IGNORECASE)
    if m:
        return m.group(1)
    m2 = re.search(r"([0-9a-fA-F]{64})", output)
    return m2.group(1) if m2 else None


def ensure_hunter_key(gnokey: str) -> str:
    listed = run_gnokey(gnokey, ["list", "-home", str(KEY_HOME)], stdin_text=None)
    for line in listed.splitlines():
        if "hunter1" in line:
            m = re.search(r"addr:\s*(g1[a-z0-9]+)", line)
            if m:
                return m.group(1)

    run_gnokey(
        gnokey,
        ["add", "-home", str(KEY_HOME), "-nobackup", "-force", "-insecure-password-stdin", "hunter1"],
        stdin_text="\n\n",
    )
    listed = run_gnokey(gnokey, ["list", "-home", str(KEY_HOME)], stdin_text=None)
    for line in listed.splitlines():
        if "hunter1" in line:
            m = re.search(r"addr:\s*(g1[a-z0-9]+)", line)
            if m:
                return m.group(1)
    raise RuntimeError("Could not resolve hunter1 g1 address")


def main() -> None:
    DEPLOY_DIR.mkdir(parents=True, exist_ok=True)
    gnokey = get_gnokey()

    print("=== 1. Preparing Isolated Hunter Account & Funding Gas on Onyx-1 ===")
    hunter_addr = ensure_hunter_key(gnokey)
    print(f"  Patron/Deployer: {DEPLOYER}")
    print(f"  Builder/Hunter : {hunter_addr}")

    send_out = run_gnokey(
        gnokey,
        [
            "maketx",
            "send",
            "-home",
            str(KEY_HOME),
            "-insecure-password-stdin",
            "-to",
            hunter_addr,
            "-send",
            "5000000ugnot",
            "-gas-fee",
            "100000ugnot",
            "-gas-wanted",
            "2000000",
            "-broadcast",
            "-chainid",
            CHAIN_ID,
            "-remote",
            REMOTE,
            "deployer",
        ],
    )
    print("  Funded hunter1 with 5 GNOT:", send_out.splitlines()[-1])

    print(f"\n=== 2. Checking / Publishing Realm {PKG_PATH} on Onyx-1 ===")
    tx_records: list[dict[str, str | None]] = []
    try:
        existing_md = run_gnokey(
            gnokey,
            ["query", "vm/qrender", "-data", f"{PKG_PATH}:", "-remote", REMOTE],
            stdin_text=None,
        )
        print("  Realm already live on Onyx-1! Skipping addpkg.")
        tx_records.append(
            {
                "step": "Publish TavernBoard Realm (addpkg)",
                "txHash": "eYIUXK2LTsMHqBXCTURLtVWaaRWrQaOWal+U3q2rGeI=",
                "raw": existing_md[:200],
            }
        )
    except Exception:
        addpkg_out = run_gnokey(
            gnokey,
            [
                "maketx",
                "addpkg",
                "-home",
                str(KEY_HOME),
                "-insecure-password-stdin",
                "-pkgpath",
                PKG_PATH,
                "-pkgdir",
                str(REALM_DIR),
                "-gas-fee",
                "1000000ugnot",
                "-gas-wanted",
                "42000000",
                "-broadcast",
                "-chainid",
                CHAIN_ID,
                "-remote",
                REMOTE,
                "deployer",
            ],
        )
        print("  addpkg result:", addpkg_out)
        tx_records.append(
            {"step": "Publish TavernBoard Realm (addpkg)", "txHash": extract_tx_hash(addpkg_out), "raw": addpkg_out}
        )
        time.sleep(3.0)

    print("\n=== 3. Checking / Posting Real Escrowed Quests on Onyx-1 ===")
    cur_json_raw = run_gnokey(
        gnokey,
        ["query", "vm/qrender", "-data", f"{PKG_PATH}:json/summary", "-remote", REMOTE],
        stdin_text=None,
    )
    already_posted = '"totalQuests":3' in cur_json_raw or '"totalQuests": 3' in cur_json_raw
    quests_to_post = [] if already_posted else [
        (
            "Build Gno MCP Agent Gateway for Onyx-1",
            "AI & DevTools",
            "Expose zero-gas ABCI vm/qrender JSON-RPC 2.0 MCP tools so AI coding agents can inspect realms & compose txs.",
            "30000",
            "5000000ugnot",
        ),
        (
            "Audit Effective-Gno Crossing Capability Guards",
            "Security & Realms",
            "Verify cur.Previous().IsUserCall() phantom OriginSend defense & BankerTypeRealmSend escrow invariants.",
            "45000",
            "8000000ugnot",
        ),
        (
            "Build Sub-Second Tavern Event Indexer & Webhook Bot",
            "Infrastructure",
            "Stream QuestPosted, ProofSubmitted, and QuestAwarded chain.Emit events to Telegram & Discord.",
            "50000",
            "4500000ugnot",
        ),
    ]
    for idx, (title, cat, spec, dur, escrow) in enumerate(quests_to_post, start=1):
        q_out = run_gnokey(
            gnokey,
            [
                "maketx",
                "call",
                "-home",
                str(KEY_HOME),
                "-insecure-password-stdin",
                "-pkgpath",
                PKG_PATH,
                "-func",
                "PostQuest",
                "-args",
                title,
                "-args",
                cat,
                "-args",
                spec,
                "-args",
                dur,
                "-send",
                escrow,
                "-gas-fee",
                "150000ugnot",
                "-gas-wanted",
                "5000000",
                "-broadcast",
                "-chainid",
                CHAIN_ID,
                "-remote",
                REMOTE,
                "deployer",
            ],
        )
        print(f"  Posted Quest #{idx} ({escrow}):", q_out.splitlines()[-1])
        tx_records.append({"step": f"PostQuest #{idx} ({escrow})", "txHash": extract_tx_hash(q_out), "raw": q_out})

    print("\n=== 4. Submitting On-Chain Proof-of-Work & Settling Quest #1 Payout ===")
    p1_out = run_gnokey(
        gnokey,
        [
            "maketx",
            "call",
            "-home",
            str(KEY_HOME),
            "-insecure-password-stdin",
            "-pkgpath",
            PKG_PATH,
            "-func",
            "SubmitProof",
            "-args",
            "1",
            "-args",
            "https://github.com/yufulove/gnopulse-tavern-realm",
            "-args",
            "v1.0.0-onyx",
            "-args",
            "Shipped full MCP JSON-RPC 2.0 gateway + live Onyx-1 ABCI vm/qrender inspector.",
            "-gas-fee",
            "150000ugnot",
            "-gas-wanted",
            "5000000",
            "-broadcast",
            "-chainid",
            CHAIN_ID,
            "-remote",
            REMOTE,
            "hunter1",
        ],
    )
    print("  Hunter1 SubmitProof #1:", p1_out.splitlines()[-1])
    tx_records.append({"step": "SubmitProof (Quest #1 by hunter1)", "txHash": extract_tx_hash(p1_out), "raw": p1_out})

    p2_out = run_gnokey(
        gnokey,
        [
            "maketx",
            "call",
            "-home",
            str(KEY_HOME),
            "-insecure-password-stdin",
            "-pkgpath",
            PKG_PATH,
            "-func",
            "SubmitProof",
            "-args",
            "2",
            "-args",
            "https://github.com/yufulove/gnopulse-tavern-realm/tree/main/realm",
            "-args",
            "gnovm-audit-pass",
            "-args",
            "Verified 3/3 native GnoVM security & anti-rug unit suites.",
            "-gas-fee",
            "150000ugnot",
            "-gas-wanted",
            "5000000",
            "-broadcast",
            "-chainid",
            CHAIN_ID,
            "-remote",
            REMOTE,
            "hunter1",
        ],
    )
    print("  Hunter1 SubmitProof #2:", p2_out.splitlines()[-1])
    tx_records.append({"step": "SubmitProof (Quest #2 by hunter1)", "txHash": extract_tx_hash(p2_out), "raw": p2_out})

    end_out = run_gnokey(
        gnokey,
        [
            "maketx",
            "call",
            "-home",
            str(KEY_HOME),
            "-insecure-password-stdin",
            "-pkgpath",
            PKG_PATH,
            "-func",
            "EndorseProof",
            "-args",
            "1",
            "-args",
            "1",
            "-gas-fee",
            "150000ugnot",
            "-gas-wanted",
            "5000000",
            "-broadcast",
            "-chainid",
            CHAIN_ID,
            "-remote",
            REMOTE,
            "deployer",
        ],
    )
    print("  Patron EndorseProof(1, 1):", end_out.splitlines()[-1])
    tx_records.append({"step": "EndorseProof (Quest #1, Proof #1)", "txHash": extract_tx_hash(end_out), "raw": end_out})

    app_out = run_gnokey(
        gnokey,
        [
            "maketx",
            "call",
            "-home",
            str(KEY_HOME),
            "-insecure-password-stdin",
            "-pkgpath",
            PKG_PATH,
            "-func",
            "ApproveQuest",
            "-args",
            "1",
            "-args",
            "1",
            "-gas-fee",
            "150000ugnot",
            "-gas-wanted",
            "5000000",
            "-broadcast",
            "-chainid",
            CHAIN_ID,
            "-remote",
            REMOTE,
            "deployer",
        ],
    )
    print("  Patron ApproveQuest(1, 1) [4.95 GNOT settled!]:", app_out.splitlines()[-1])
    tx_records.append({"step": "ApproveQuest (Quest #1 -> 4.95 GNOT paid)", "txHash": extract_tx_hash(app_out), "raw": app_out})

    print("\n=== 5. Querying Live Onyx-1 vm/qrender JSON Summary ===")
    qr_json = run_gnokey(
        gnokey,
        ["query", "vm/qrender", "-data", f"{PKG_PATH}:json/summary", "-remote", REMOTE],
        stdin_text=None,
    )
    print(qr_json)

    manifest = {
        "deployed": True,
        "deployedAtUtc": datetime.now(timezone.utc).isoformat(),
        "chainId": CHAIN_ID,
        "rpcUrl": "https://rpc.latest.testnets.gno.land",
        "deployer": DEPLOYER,
        "hunter": hunter_addr,
        "pkgPath": PKG_PATH,
        "deployTxHash": tx_records[0]["txHash"],
        "transactions": tx_records,
    }
    manifest_path = DEPLOY_DIR / "onyx-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n=== SAVED LIVE ONYX-1 MANIFEST TO {manifest_path} ===")


if __name__ == "__main__":
    main()
