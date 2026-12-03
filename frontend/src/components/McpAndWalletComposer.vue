<template>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
    <!-- Crossing Transaction Composer (Adena + gnokey) -->
    <section class="rounded-xl border border-stone-800 bg-stone-900/60 p-5">
      <h2 class="text-base font-semibold text-amber-100 mb-1">
        🛠️ Crossing Realm Tx Composer (<code class="text-amber-300">Adena</code> + <code class="text-amber-300">gnokey</code>)
      </h2>
      <p class="text-xs text-stone-400 mb-4">
        Generate exact <code class="text-stone-300">/vm.m_call</code> wallet payloads or <code class="text-stone-300">gnokey maketx call</code> commands for Onyx-1
      </p>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs mb-3">
        <label class="block">
          <span class="text-stone-400">Crossing Function</span>
          <select
            v-model="funcName"
            class="mt-1 w-full rounded border border-stone-700 bg-stone-950 px-3 py-2 text-stone-100"
            @change="syncPresetArgs"
          >
            <option value="PostQuest">PostQuest (Escrow ugnot)</option>
            <option value="SubmitProof">SubmitProof (Builder PoW)</option>
            <option value="EndorseProof">EndorseProof (Peer Vote)</option>
            <option value="ApproveQuest">ApproveQuest (Release Payout)</option>
            <option value="ReclaimExpiredQuest">ReclaimExpiredQuest (Refund)</option>
          </select>
        </label>

        <label class="block">
          <span class="text-stone-400">Attach Escrow (<code class="text-amber-300">ugnot</code>)</span>
          <input
            v-model.number="sendUgnot"
            type="number"
            min="0"
            step="100000"
            class="mt-1 w-full rounded border border-stone-700 bg-stone-950 px-3 py-2 font-mono text-stone-100"
          />
        </label>
      </div>

      <label class="block text-xs mb-3">
        <span class="text-stone-400">Arguments (JSON Array of strings)</span>
        <input
          v-model="argsJson"
          type="text"
          class="mt-1 w-full rounded border border-stone-700 bg-stone-950 px-3 py-2 font-mono text-stone-100"
        />
      </label>

      <button
        type="button"
        class="rounded-lg bg-amber-500 px-4 py-2 text-xs font-bold text-stone-950 hover:bg-amber-400 transition"
        @click="handleCompose"
      >
        Compose Onyx-1 Transaction Payload
      </button>

      <div v-if="composed" class="mt-4 space-y-2 text-[11px] font-mono">
        <div class="text-stone-400">gnokey CLI Command:</div>
        <pre class="overflow-x-auto rounded border border-stone-800 bg-stone-950 p-2.5 text-amber-300">{{ composed.gnokey_cli }}</pre>
      </div>
    </section>

    <!-- MCP JSON-RPC 2.0 Agent Playground -->
    <section class="rounded-xl border border-stone-800 bg-stone-900/60 p-5">
      <div class="flex items-center justify-between mb-1">
        <h2 class="text-base font-semibold text-amber-100">🤖 Model Context Protocol (<code class="text-amber-300">POST /mcp</code>) Agent Gateway</h2>
        <span class="rounded bg-amber-500/15 px-2 py-0.5 font-mono text-[11px] text-amber-300">JSON-RPC 2.0</span>
      </div>
      <p class="text-xs text-stone-400 mb-4">
        AI agents (Claude, Cursor, Antigravity) discover open Gno quests &amp; compose crossing transactions autonomously
      </p>

      <div class="flex flex-wrap gap-2 mb-3">
        <button
          v-for="tool in ['tools/list', 'gno_chain_telemetry', 'gno_list_quests', 'gno_render_gnoweb']"
          :key="tool"
          type="button"
          class="rounded border border-stone-700 bg-stone-950 px-3 py-1.5 font-mono text-xs text-stone-200 hover:border-amber-500/60 hover:text-amber-300 transition"
          @click="invokeMcpDemo(tool)"
        >
          Run {{ tool }}
        </button>
      </div>

      <pre class="h-52 overflow-auto rounded-lg border border-stone-800 bg-stone-950 p-3 text-[11px] font-mono text-emerald-300 whitespace-pre-wrap">{{ mcpOutput }}</pre>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { standaloneComposeTx, standaloneInvokeMcp } from "../standaloneGnoRpc";
import type { ComposedTx } from "../types";

const props = defineProps<{
  selectedQuestId: number | null;
}>();

const funcName = ref<string>("PostQuest");
const sendUgnot = ref<number>(1000000);
const argsJson = ref<string>('["Build Gno Subgraph Indexer", "AI & DevTools", "Index QuestPosted events", "1000"]');
const composed = ref<ComposedTx | null>(null);
const mcpOutput = ref<string>("// Click any MCP tool above to execute live JSON-RPC 2.0 against /mcp");

watch(
  () => props.selectedQuestId,
  (qid) => {
    if (qid) {
      funcName.value = "SubmitProof";
      sendUgnot.value = 0;
      argsJson.value = JSON.stringify([
        String(qid),
        "https://github.com/yufulove/gnopulse-tavern-realm",
        "c0ffee42",
        "Implemented full Realm + ABCI MCP server",
      ]);
      void handleCompose();
    }
  }
);

function syncPresetArgs(): void {
  if (funcName.value === "PostQuest") {
    sendUgnot.value = 1000000;
    argsJson.value = '["Build Gno Subgraph Indexer", "AI & DevTools", "Index QuestPosted events", "1000"]';
  } else if (funcName.value === "SubmitProof") {
    sendUgnot.value = 0;
    argsJson.value = '["1", "https://github.com/yufulove/gnopulse-tavern-realm", "a1b2c3d4", "Verified deliverable"]';
  } else if (funcName.value === "EndorseProof" || funcName.value === "ApproveQuest") {
    sendUgnot.value = 0;
    argsJson.value = '["1", "1"]';
  } else {
    sendUgnot.value = 0;
    argsJson.value = '["1"]';
  }
}

async function handleCompose(): Promise<void> {
  let parsedArgs: string[] = [];
  try {
    parsedArgs = JSON.parse(argsJson.value) as string[];
  } catch {
    parsedArgs = [argsJson.value];
  }
  try {
    const resp = await fetch("./api/compose-tx", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        func_name: funcName.value,
        args: parsedArgs,
        send_ugnot: sendUgnot.value,
      }),
    });
    const ct = resp.headers.get("content-type") || "";
    if (resp.ok && ct.includes("application/json")) {
      composed.value = (await resp.json()) as ComposedTx;
      return;
    }
  } catch {
    // Client-side composer on GitHub Pages
  }
  composed.value = standaloneComposeTx(funcName.value, parsedArgs, sendUgnot.value);
}

async function invokeMcpDemo(target: string): Promise<void> {
  const payload =
    target === "tools/list"
      ? { jsonrpc: "2.0", id: 1, method: "tools/list" }
      : {
          jsonrpc: "2.0",
          id: 2,
          method: "tools/call",
          params: {
            name: target,
            arguments: target === "gno_render_gnoweb" ? { pkg_path: "gno.land/r/sys/users", subpath: "" } : {},
          },
        };
  try {
    const resp = await fetch("./mcp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const ct = resp.headers.get("content-type") || "";
    if (resp.ok && ct.includes("application/json")) {
      const json = await resp.json();
      mcpOutput.value = JSON.stringify(json, null, 2);
      return;
    }
  } catch {
    // Live browser-to-Onyx ABCI MCP gateway simulation on GitHub Pages
  }
  const sim = await standaloneInvokeMcp(target);
  mcpOutput.value = JSON.stringify(sim, null, 2);
}

onMounted(async () => {
  await handleCompose();
  await invokeMcpDemo("gno_chain_telemetry");
});
</script>
