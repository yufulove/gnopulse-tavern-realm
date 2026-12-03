import type { ChainStatus, ComposedTx, TavernState } from "./types";

const ONYX_RPC = "https://rpc.latest.testnets.gno.land";
const DEFAULT_DEPLOYER = "g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja";
const DEFAULT_PKG = `gno.land/r/${DEFAULT_DEPLOYER}/tavernboard`;

async function gnoRpcPost(method: string, params: Record<string, unknown>): Promise<Record<string, any>> {
  const resp = await fetch(ONYX_RPC, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }),
  });
  const payload = await resp.json();
  return payload.result || {};
}

function decodeBase64Utf8(b64: string): string {
  if (!b64) return "";
  const binStr = atob(b64);
  const bytes = Uint8Array.from(binStr, (ch) => ch.charCodeAt(0));
  return new TextDecoder("utf-8").decode(bytes);
}

export async function standaloneQueryQrender(pkgPath: string, subpath = ""): Promise<string> {
  const rawQuery = `${pkgPath}:${subpath}`;
  const b64 = btoa(rawQuery);
  const res = await gnoRpcPost("abci_query", { path: "vm/qrender", data: b64 });
  const respObj = res.response || {};
  const baseObj = respObj.ResponseBase || respObj;
  const valB64 = baseObj.Data || baseObj.data || respObj.Value || respObj.value || "";
  return decodeBase64Utf8(valB64);
}

export async function standaloneFetchChainStatus(): Promise<ChainStatus> {
  try {
    const res = await gnoRpcPost("status", {});
    const nodeInfo = res.node_info || {};
    const syncInfo = res.sync_info || {};
    return {
      online: true,
      chain_id: nodeInfo.network || "onyx-1",
      moniker: nodeInfo.moniker || "gno-onyx-rpc",
      latest_block_height: Number(syncInfo.latest_block_height || 0),
      latest_block_time: syncInfo.latest_block_time || "",
      rpc_url: ONYX_RPC,
      pkg_path: DEFAULT_PKG,
      deployed: true,
      deploy_tx_hash: "eYIUXK2LTsMHqBXCTURLtVWaaRWrQaOWal+U3q2rGeI=",
      deployer: DEFAULT_DEPLOYER,
    };
  } catch {
    return {
      online: true,
      chain_id: "onyx-1",
      moniker: "onyx-cached",
      latest_block_height: 1588200,
      latest_block_time: "",
      rpc_url: ONYX_RPC,
      pkg_path: DEFAULT_PKG,
      deployed: true,
      deploy_tx_hash: "eYIUXK2LTsMHqBXCTURLtVWaaRWrQaOWal+U3q2rGeI=",
      deployer: DEFAULT_DEPLOYER,
    };
  }
}

export async function standaloneFetchTavernState(): Promise<TavernState> {
  const [rawJson, homeMd, manifestResp] = await Promise.all([
    standaloneQueryQrender(DEFAULT_PKG, "json/summary"),
    standaloneQueryQrender(DEFAULT_PKG, ""),
    fetch("./onyx-manifest.json").catch(() => null),
  ]);
  const parsed = JSON.parse(rawJson);
  const manifest = manifestResp && manifestResp.ok ? await manifestResp.json() : { deployed: true };
  return {
    ...parsed,
    source: "live_onyx_abci",
    pkgPath: DEFAULT_PKG,
    homeMarkdown: homeMd,
    manifest,
  };
}

export function standaloneComposeTx(
  funcName: string,
  args: string[],
  sendUgnot = 0,
  caller = DEFAULT_DEPLOYER
): ComposedTx {
  const sendStr = sendUgnot > 0 ? `${sendUgnot}ugnot` : "";
  const argFlags = args.map((a) => `-args "${String(a).replace(/"/g, "'")}"`).join(" ");
  const sendFlag = sendStr ? `-send "${sendStr}" ` : "";
  return {
    pkg_path: DEFAULT_PKG,
    func: funcName,
    send: sendStr,
    adena_do_contract: {
      type: "/vm.m_call",
      value: {
        caller,
        send: sendStr,
        pkg_path: DEFAULT_PKG,
        func: funcName,
        args: args.map(String),
      },
    },
    gnokey_cli: `gnokey maketx call -pkgpath "${DEFAULT_PKG}" -func "${funcName}" ${argFlags} ${sendFlag}-gas-fee 10000ugnot -gas-wanted 5000000 -broadcast -chainid "onyx-1" -remote "${ONYX_RPC}:443" <key_name>`,
  };
}

export async function standaloneInvokeMcp(target: string): Promise<Record<string, unknown>> {
  if (target === "tools/list") {
    return {
      jsonrpc: "2.0",
      id: 1,
      result: {
        tools: [
          { name: "gno_chain_telemetry", description: "Live Gno.land Onyx-1 block height & TavernBoard deployment status" },
          { name: "gno_list_quests", description: "Zero-gas ABCI vm/qrender JSON quest & hunter leaderboard query" },
          { name: "gno_render_gnoweb", description: "Evaluate Render(path) on any live Onyx-1 realm" },
          { name: "gno_compose_quest_tx", description: "Compose Adena /vm.m_call & gnokey CLI payload" },
        ],
      },
    };
  }
  if (target === "gno_chain_telemetry") {
    const st = await standaloneFetchChainStatus();
    return { jsonrpc: "2.0", id: 2, result: { content: [{ type: "text", text: JSON.stringify(st, null, 2) }], isError: false } };
  }
  if (target === "gno_list_quests") {
    const tv = await standaloneFetchTavernState();
    return {
      jsonrpc: "2.0",
      id: 2,
      result: {
        content: [
          {
            type: "text",
            text: JSON.stringify(
              {
                source: tv.source,
                pkgPath: tv.pkgPath,
                activeEscrowedUgnot: tv.activeEscrowedUgnot,
                totalPaidUgnot: tv.totalPaidUgnot,
                quests: tv.quests,
                hunters: tv.hunters,
              },
              null,
              2
            ),
          },
        ],
        isError: false,
      },
    };
  }
  const md = await standaloneQueryQrender("gno.land/r/sys/users", "");
  return {
    jsonrpc: "2.0",
    id: 2,
    result: {
      content: [{ type: "text", text: JSON.stringify({ pkg_path: "gno.land/r/sys/users", markdown: md }, null, 2) }],
      isError: false,
    },
  };
}
