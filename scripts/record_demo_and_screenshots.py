"""Automated 1080p Screenshot & Narrated Walkthrough Video Producer for TavernBoard (Gno.land Onyx-1)."""

from __future__ import annotations

import asyncio
import re
import subprocess
import sys
import time
from pathlib import Path

import aiohttp.connector
import aiohttp.resolver
import edge_tts
import httpx
import imageio_ffmpeg
from playwright.async_api import async_playwright

aiohttp.resolver.DefaultResolver = aiohttp.resolver.ThreadedResolver
aiohttp.connector.DefaultResolver = aiohttp.resolver.ThreadedResolver

ROOT_DIR = Path(__file__).resolve().parents[1]
SCREENSHOT_DIR = ROOT_DIR / "docs" / "screenshots"
VIDEO_DIR = ROOT_DIR / "demo_video"
RAW_VIDEO_DIR = VIDEO_DIR / "raw"
AUDIO_DIR = VIDEO_DIR / "audio"

VOICE = "en-US-AndrewMultilingualNeural"

NARRATION_SEGMENTS = [
    (
        "seg1_intro",
        "Welcome to TavernBoard: a trustless on-chain Guild Quest Escrow, Soulbound Reputation Ledger, "
        "and Model Context Protocol Agent Gateway built natively in Gno v1.8 for the Gnome Tavern Hackathon on Gno.land. "
        "TavernBoard is deployed and verified live on the Gno.land Onyx-1 testnet, combining idiomatic crossing capability security "
        "with zero-gas ABCI rendering and autonomous AI agent interoperability.",
    ),
    (
        "seg2_security_and_quests",
        "Under the hood, our Gno Realm enforces Effective-Gno crossing invariants: "
        "every coin-accepting entry point asserts cur.Previous().IsUserCall() before inspecting unsafe.OriginSend(), "
        "preventing ephemeral script or intermediate-realm phantom send-envelope attacks. "
        "Patrons lock native ugnot directly in the realm's BankerTypeRealmSend vault, builders submit verifiable GitHub commit proofs, "
        "peers cast sybil-resistant endorsements, and patrons atomically settle 99 percent payouts while minting soulbound Tavern XP.",
    ),
    (
        "seg3_abci_and_mcp",
        "Our live Quest Hall streams real-time state straight from Onyx-1 via zero-gas ABCI vm/qrender queries—both human-readable "
        "gnoweb Markdown and structured JSON summaries. "
        "Below, our Crossing Transaction Composer builds ready-to-sign Adena Wallet payloads and gnokey CLI commands, "
        "while our built-in JSON-RPC 2.0 MCP server lets Claude, Cursor, and Antigravity agents discover open Gno bounties "
        "and inspect live system realms autonomously. Thank you for exploring TavernBoard!",
    ),
]


def get_media_duration_sec(ffmpeg_exe: str, media_path: Path) -> float:
    proc = subprocess.run([ffmpeg_exe, "-i", str(media_path)], capture_output=True, text=True, check=False)
    output = (proc.stderr or "") + (proc.stdout or "")
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", output)
    if not match:
        raise RuntimeError(f"Could not parse duration from {media_path}: {output[-300:]}")
    hrs, mins, secs = int(match.group(1)), int(match.group(2)), float(match.group(3))
    return hrs * 3600 + mins * 60 + secs


async def synthesize_narration(ffmpeg_exe: str) -> tuple[Path, list[float]]:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    durations: list[float] = []
    mp3_paths: list[Path] = []

    for name, text in NARRATION_SEGMENTS:
        out_mp3 = AUDIO_DIR / f"{name}.mp3"
        if not (out_mp3.exists() and out_mp3.stat().st_size > 2048):
            for attempt in range(4):
                try:
                    comm = edge_tts.Communicate(text, VOICE, rate="+4%")
                    await comm.save(str(out_mp3))
                    break
                except Exception as exc:
                    if attempt == 3:
                        raise
                    await asyncio.sleep(1.5 * (attempt + 1))
        dur = get_media_duration_sec(ffmpeg_exe, out_mp3)
        durations.append(dur)
        mp3_paths.append(out_mp3)
        print(f"  Synthesized {name}.mp3 ({dur:.2f}s)")

    concat_txt = AUDIO_DIR / "concat_list.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in mp3_paths), encoding="utf-8")

    full_audio = AUDIO_DIR / "full_narration.m4a"
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-af",
            "apad=pad_dur=1.2",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(full_audio),
        ],
        check=True,
        capture_output=True,
    )
    return full_audio, durations


async def wait_for_backend(url: str, timeout_s: float = 25.0) -> None:
    t0 = time.monotonic()
    async with httpx.AsyncClient(timeout=6.0) as client:
        while time.monotonic() - t0 < timeout_s:
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    return
            except Exception:
                await asyncio.sleep(0.4)
    raise RuntimeError(f"Backend did not become ready at {url}")


async def record_walkthrough(seg_durations: list[float]) -> Path:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    for old in RAW_VIDEO_DIR.glob("*.webm"):
        old.unlink()

    d1, d2, d3 = seg_durations

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)

        # 1. Crisp 1920x1080 PNG screenshots
        s_ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
        s_page = await s_ctx.new_page()
        await s_page.goto("http://127.0.0.1:8096", wait_until="networkidle")
        await s_page.wait_for_timeout(2000)
        await s_page.screenshot(path=str(SCREENSHOT_DIR / "01-tavern-quests-live-onyx.png"))
        await s_page.evaluate("window.scrollTo({ top: document.body.scrollHeight, behavior: 'instant' })")
        await s_page.wait_for_timeout(500)
        await s_page.screenshot(path=str(SCREENSHOT_DIR / "02-mcp-and-tx-composer.png"))
        await s_ctx.close()

        # 2. Interactive 1920x1080 video capture
        v_ctx = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(RAW_VIDEO_DIR),
            record_video_size={"width": 1920, "height": 1080},
        )
        page = await v_ctx.new_page()
        t_start = time.monotonic()
        await page.goto("http://127.0.0.1:8096", wait_until="networkidle")

        await page.evaluate(
            """() => {
              const b = document.createElement('div');
              b.id = 'gno-banner';
              b.style.cssText = 'position:fixed;bottom:22px;right:28px;z-index:9999;padding:10px 18px;border-radius:10px;background:rgba(12,10,9,0.94);border:1px solid rgba(245,158,11,0.55);color:#fef3c7;font-family:monospace;font-size:13px;box-shadow:0 10px 30px rgba(0,0,0,0.6);';
              b.textContent = 'LIVE ON GNO.LAND ONYX-1 TESTNET · EFFECTIVE-GNO v1.8 REALM + MCP SERVER';
              document.body.appendChild(b);
            }"""
        )

        # Segment 1: Header, Connect Adena simulation, KPI cards
        await page.wait_for_timeout(2500)
        btns = page.locator("header button")
        if await btns.count() > 0:
            await btns.first.click()
        rem1 = max(1.5, d1 - (time.monotonic() - t_start))
        await page.wait_for_timeout(int(rem1 * 1000))

        # Segment 2: Live Escrowed Quests, Hunter Leaderboard, vm/qrender Markdown
        t_seg2 = time.monotonic()
        await page.evaluate("window.scrollTo({ top: 210, behavior: 'smooth' })")
        await page.evaluate(
            "document.getElementById('gno-banner').textContent = 'REAL ON-CHAIN UGNOT ESCROW · 4.95 GNOT SETTLED + 12.50 GNOT ACTIVE';"
        )
        await page.wait_for_timeout(int(max(2.0, d2 * 0.55) * 1000))
        compose_btns = page.locator("button:has-text('Compose SubmitProof Tx')")
        if await compose_btns.count() > 0:
            await compose_btns.first.click()
        rem2 = max(1.0, d2 - (time.monotonic() - t_seg2))
        await page.wait_for_timeout(int(rem2 * 1000))

        # Segment 3: Crossing Tx Composer + Live MCP JSON-RPC 2.0 Calls
        t_seg3 = time.monotonic()
        await page.evaluate("window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' })")
        await page.evaluate(
            "document.getElementById('gno-banner').textContent = 'ZERO-GAS ABCI VM/QRENDER + MODEL CONTEXT PROTOCOL (POST /MCP)';"
        )
        await page.wait_for_timeout(2200)
        for label in ["Run tools/list", "Run gno_list_quests", "Run gno_render_gnoweb"]:
            b = page.locator(f"button:has-text('{label}')")
            if await b.count() > 0:
                await b.first.click()
                await page.wait_for_timeout(2600)

        rem3 = max(1.5, d3 + 1.2 - (time.monotonic() - t_seg3))
        await page.wait_for_timeout(int(rem3 * 1000))

        vid = page.video
        await v_ctx.close()
        await browser.close()
        if vid is None:
            raise RuntimeError("No Playwright video produced")
        return Path(await vid.path())


async def main() -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8096"],
        cwd=str(ROOT_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        await wait_for_backend("http://127.0.0.1:8096/api/tavern")
        full_audio, seg_durs = await synthesize_narration(ffmpeg_exe)
        raw_webm = await record_walkthrough(seg_durs)

        final_mp4 = VIDEO_DIR / "tavernboard_demo_1080p.mp4"
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i",
                str(raw_webm),
                "-i",
                str(full_audio),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-r",
                "30",
                "-c:a",
                "copy",
                "-shortest",
                "-movflags",
                "+faststart",
                str(final_mp4),
            ],
            check=True,
            capture_output=True,
        )
        dur = get_media_duration_sec(ffmpeg_exe, final_mp4)
        mb = final_mp4.stat().st_size / (1024 * 1024)
        print(f"=== DONE: {final_mp4} ({dur:.1f}s, {mb:.2f} MB) ===")
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    asyncio.run(main())
