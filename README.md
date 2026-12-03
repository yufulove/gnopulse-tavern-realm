# TavernBoard — Trustless On-Chain Guild Quest Escrow, Soulbound Reputation & MCP Gateway for Gno.land

> **Submitted to Gnome Tavern Hackathon | Gno.land (`$40,000` Prize Pool)** — **DoraHacks Build**: [https://dorahacks.io/build/53091](https://dorahacks.io/build/53091)  
> **Live `gnoweb` Deployment (`onyx-1`)**: [https://onyx.testnets.gno.land/r/g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja/tavernboard](https://onyx.testnets.gno.land/r/g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja/tavernboard)  
> **Live Onyx-1 Realm Path**: `gno.land/r/g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja/tavernboard`  
> **Realm Deployment Tx (`onyx-1` Block `#1587956`)**: `eYIUXK2LTsMHqBXCTURLtVWaaRWrQaOWal+U3q2rGeI=`  
> **Target RPC**: `https://rpc.latest.testnets.gno.land:443` (`onyx-1`)

![TavernBoard Live Onyx-1 Quest Hall](docs/screenshots/01-tavern-quests-live-onyx.png)

---

## 1. Overview & Motivation

**TavernBoard** turns Gno.land Realms into a self-custodial, AI-interoperable open-source bounty & reputation protocol. Patrons lock native `ugnot` directly inside the Realm, builders submit verifiable repository & commit-hash proofs, community peers cast sybil-resistant endorsements, and patrons atomically settle payouts (`99%` to builder + `1%` Guild Treasury) while minting soulbound **Tavern XP** (`Apprentice Gnome` → `Journeyman Builder` → `Tavern Master` → `Grandmaster Gnome`).

Unlike traditional Web3 bounty boards that rely on off-chain indexers or centralized databases, **TavernBoard** leverages Gno v1.8's unique strengths:
1. **Effective-Gno Crossing Capability Security (`cur realm`, `cur.Previous().IsUserCall()`)**: Defends `PostQuest` against ephemeral `maketx run` or intermediate-realm phantom `unsafe.OriginSend()` envelope drain attacks, while using `banker.NewBanker(banker.BankerTypeRealmSend, cur)` for deterministic native coin custody.
2. **Anti-Rug Deadline Escrow**: Patrons can reclaim expired `ugnot` after `DeadlineHeight` *only* if zero hunter proofs were submitted—preventing malicious patrons from rug-pulling builders who already delivered work.
3. **Dual-Mode `Render(path)` (`gnoweb` Markdown + Zero-Gas Structured JSON)**:
   - `Render("")`, `Render("quest/<id>")`, and `Render("hunter/<g1_addr>")` render rich native `gnoweb` Markdown pages.
   - `Render("json/summary")` exposes zero-gas structured JSON over Tendermint2 ABCI `vm/qrender`.
4. **Built-In Model Context Protocol (`POST /mcp`, JSON-RPC 2.0) Agent Server**: Allows Claude, Cursor, and Antigravity AI coding agents to autonomously discover open Gno bounties (`gno_list_quests`), inspect live Gno realms (`gno_render_gnoweb`), and compose ready-to-sign Adena Wallet `/vm.m_call` & `gnokey maketx call` payloads (`gno_compose_quest_tx`).

![MCP JSON-RPC 2.0 Gateway & Crossing Tx Composer](docs/screenshots/02-mcp-and-tx-composer.png)

---

## 2. Live Gno.land `onyx-1` Testnet Verification

Anyone can query our live deployed Realm directly on `onyx-1` with zero gas:

```bash
# 1. Render the full TavernBoard Markdown view from live Onyx-1
gnokey query vm/qrender \
  -data "gno.land/r/g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja/tavernboard:" \
  -remote "https://rpc.latest.testnets.gno.land:443"

# 2. Query zero-gas structured JSON telemetry & quest state
gnokey query vm/qrender \
  -data "gno.land/r/g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja/tavernboard:json/summary" \
  -remote "https://rpc.latest.testnets.gno.land:443"
```

- **Patron / Deployer Account (`onyx-1`)**: `g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja`
- **Builder / Hunter Account (`onyx-1`)**: `g1phe8g0q3cmgqz8ykvr3hcztzna73r4vj6shssk`
- **Full On-Chain Receipt Manifest**: [`deployments/onyx-manifest.json`](deployments/onyx-manifest.json)

---

## 3. Repository Structure & Quick Start

```text
gnopulse-tavern-realm/
├── realm/
│   ├── gnomod.toml                # Gno 0.9 / v1.8 module manifest
│   ├── tavernboard.gno            # Stateful Quest Escrow, XP Ledger & gnoweb/JSON Renderer
│   └── tavernboard_test.gno       # Native GnoVM crossing, anti-rug & security unit tests
├── backend/
│   ├── app/gno_abci.py            # Async Tendermint2 / Onyx-1 ABCI vm/qrender & Tx Composer
│   ├── app/mcp_server.py          # MCP JSON-RPC 2.0 server (4 Gno tools for AI agents)
│   ├── app/main.py                # FastAPI REST + MCP + SPA server
│   └── tests/test_tavern_backend.py # Pytest unit & live Onyx-1 ABCI integration suite
├── frontend/                      # Vue 3 (<script setup> + TypeScript) + TailwindCSS dApp
├── deployments/
│   └── onyx-manifest.json         # Verified Onyx-1 deployment & transaction hashes
└── scripts/
    ├── deploy_onyx.py             # Automated Onyx-1 addpkg & multi-actor quest seeder
    └── record_demo_and_screenshots.py
```

### Run All Tests & Launch Locally

```bash
# 1. Run native GnoVM Realm unit tests (3/3 suites)
cd realm && gno test -v . && cd ..

# 2. Run FastAPI + MCP + Live Onyx-1 ABCI integration tests
pip install -r requirements.txt
pytest -v

# 3. Build Vue 3 dApp & start server on http://127.0.0.1:8096
cd frontend && npm install && npm run build && cd ..
uvicorn backend.app.main:app --host 127.0.0.1 --port 8096
```

---

## 4. License

Released under the [MIT License](LICENSE).
