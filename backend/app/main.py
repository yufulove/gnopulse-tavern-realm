"""FastAPI Server for TavernBoard — Gno.land Quest Escrow, gnoweb Inspector & MCP Gateway."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import Body, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.app.gno_abci import GnoAbciInspector
from backend.app.mcp_server import handle_mcp_jsonrpc

ROOT_DIR = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT_DIR / "deployments" / "onyx-manifest.json"
DIST_DIR = ROOT_DIR / "frontend" / "dist"


class ComposeTxRequest(BaseModel):
    func_name: str = Field(..., examples=["PostQuest"])
    args: list[str] = Field(default_factory=list)
    send_ugnot: int = Field(0, ge=0)
    caller: str = Field("g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.inspector = GnoAbciInspector(MANIFEST_PATH)
    try:
        yield
    finally:
        await app.state.inspector.close()


app = FastAPI(
    title="TavernBoard — Gno.land Guild Quest Escrow & MCP Gateway",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "TavernBoard Gno.land Onyx-1 v1.0"}


@app.get("/api/chain-status")
async def chain_status() -> dict[str, Any]:
    inspector: GnoAbciInspector = app.state.inspector
    return await inspector.fetch_chain_status()


@app.get("/api/tavern")
async def tavern_state() -> dict[str, Any]:
    inspector: GnoAbciInspector = app.state.inspector
    return await inspector.fetch_tavern_state()


@app.get("/api/qrender")
async def live_qrender(
    pkg_path: str = Query("gno.land/r/sys/users"),
    subpath: str = Query(""),
) -> dict[str, str]:
    inspector: GnoAbciInspector = app.state.inspector
    md = await inspector.query_qrender(pkg_path, subpath)
    return {"pkg_path": pkg_path, "subpath": subpath, "markdown": md}


@app.post("/api/compose-tx")
async def compose_tx(req: ComposeTxRequest) -> dict[str, Any]:
    inspector: GnoAbciInspector = app.state.inspector
    return inspector.compose_transaction(
        func_name=req.func_name,
        args=req.args,
        send_ugnot=req.send_ugnot,
        caller=req.caller,
    )


@app.post("/mcp")
async def mcp_endpoint(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    inspector: GnoAbciInspector = app.state.inspector
    return await handle_mcp_jsonrpc(inspector, payload)


if DIST_DIR.exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> FileResponse:
        candidate = DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(DIST_DIR / "index.html"))
