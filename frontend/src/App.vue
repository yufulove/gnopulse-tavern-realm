<template>
  <div class="min-h-screen bg-stone-950 text-stone-100">
    <TavernHeader
      :status="chainStatus"
      :wallet-addr="walletAddr"
      @connect-adena="connectAdena"
    />

    <main class="mx-auto max-w-7xl px-6 py-6 space-y-6">
      <!-- Top KPI Strip -->
      <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div class="rounded-xl border border-stone-800 bg-stone-900/60 p-4">
          <div class="text-xs text-stone-400">Active Escrowed Bounty Pool</div>
          <div class="mt-1 font-mono text-2xl font-bold text-amber-300">
            {{ ((tavern?.activeEscrowedUgnot ?? 0) / 1_000_000).toFixed(2) }} GNOT
          </div>
          <div class="mt-1 text-[11px] text-stone-400">100% Realm-custodied native ugnot</div>
        </div>

        <div class="rounded-xl border border-stone-800 bg-stone-900/60 p-4">
          <div class="text-xs text-stone-400">Settled Builder Payouts</div>
          <div class="mt-1 font-mono text-2xl font-bold text-emerald-400">
            {{ ((tavern?.totalPaidUgnot ?? 0) / 1_000_000).toFixed(2) }} GNOT
          </div>
          <div class="mt-1 text-[11px] text-stone-400">99% Direct to Hunter · 1% Guild Fee</div>
        </div>

        <div class="rounded-xl border border-stone-800 bg-stone-900/60 p-4">
          <div class="text-xs text-stone-400">Security Architecture</div>
          <div class="mt-1 font-mono text-2xl font-bold text-stone-100">cur.Previous()</div>
          <div class="mt-1 text-[11px] text-emerald-400">Phantom OriginSend Defense · 3/3 gno test</div>
        </div>

        <div class="rounded-xl border border-stone-800 bg-stone-900/60 p-4">
          <div class="text-xs text-stone-400">Agent Interoperability</div>
          <div class="mt-1 font-mono text-2xl font-bold text-amber-200">MCP JSON-RPC</div>
          <div class="mt-1 text-[11px] text-stone-400">Zero-gas ABCI vm/qrender + Tx Builder</div>
        </div>
      </section>

      <QuestHallPanel
        :quests="tavern?.quests || []"
        :hunters="tavern?.hunters || []"
        :source="tavern?.source || 'loading'"
        :qrender-markdown="qrenderText"
        @prefill-proof="selectedQuestId = $event"
        @probe-sys-users="probeSysUsers"
      />

      <McpAndWalletComposer :selected-quest-id="selectedQuestId" />
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import McpAndWalletComposer from "./components/McpAndWalletComposer.vue";
import QuestHallPanel from "./components/QuestHallPanel.vue";
import TavernHeader from "./components/TavernHeader.vue";
import { standaloneFetchChainStatus, standaloneFetchTavernState, standaloneQueryQrender } from "./standaloneGnoRpc";
import type { ChainStatus, TavernState } from "./types";

const chainStatus = ref<ChainStatus | null>(null);
const tavern = ref<TavernState | null>(null);
const qrenderText = ref<string>("Loading live Gno.land Onyx-1 vm/qrender output...");
const walletAddr = ref<string>("");
const selectedQuestId = ref<number | null>(null);

async function loadAll(): Promise<void> {
  try {
    const [stRes, tvRes] = await Promise.all([fetch("./api/chain-status"), fetch("./api/tavern")]);
    const ct = stRes.headers.get("content-type") || "";
    if (stRes.ok && tvRes.ok && ct.includes("application/json")) {
      chainStatus.value = (await stRes.json()) as ChainStatus;
      tavern.value = (await tvRes.json()) as TavernState;
      qrenderText.value = tavern.value.homeMarkdown;
      return;
    }
  } catch {
    // Fallback to direct browser Gno.land Onyx-1 ABCI RPC on GitHub Pages
  }
  const [st, tv] = await Promise.all([standaloneFetchChainStatus(), standaloneFetchTavernState()]);
  chainStatus.value = st;
  tavern.value = tv;
  qrenderText.value = tv.homeMarkdown;
}

async function probeSysUsers(): Promise<void> {
  try {
    const res = await fetch("./api/qrender?pkg_path=gno.land/r/sys/users&subpath=");
    const ct = res.headers.get("content-type") || "";
    if (res.ok && ct.includes("application/json")) {
      const data = (await res.json()) as { markdown: string };
      qrenderText.value = data.markdown;
      return;
    }
  } catch {
    // Direct Onyx-1 ABCI vm/qrender fallback
  }
  qrenderText.value = await standaloneQueryQrender("gno.land/r/sys/users", "");
}

async function connectAdena(): Promise<void> {
  const win = window as unknown as { adena?: { AddEstablish: (name: string) => Promise<void>; GetAccount: () => Promise<{ data?: { address?: string } }> } };
  if (win.adena) {
    await win.adena.AddEstablish("TavernBoard");
    const acct = await win.adena.GetAccount();
    walletAddr.value = acct?.data?.address || "";
  } else {
    walletAddr.value = chainStatus.value?.deployer || "g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja";
  }
}

onMounted(async () => {
  await loadAll();
});
</script>
