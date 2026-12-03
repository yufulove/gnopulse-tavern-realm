<template>
  <header class="border-b border-amber-900/40 bg-stone-950/95 backdrop-blur">
    <div class="mx-auto max-w-7xl px-6 py-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
      <div>
        <div class="flex items-center gap-3">
          <span class="h-3 w-3 rounded-full bg-amber-400 animate-pulse"></span>
          <h1 class="text-xl font-bold tracking-tight text-amber-100">
            TavernBoard <span class="text-amber-400 font-mono text-sm">Gno.land Realm + MCP v1.0</span>
          </h1>
          <span class="rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-xs font-medium text-amber-300">
            Gnome Tavern Hackathon · Effective-Gno v1.8
          </span>
        </div>
        <p class="mt-1 text-xs text-stone-400 font-mono truncate">
          Realm Path: {{ status?.pkg_path || "gno.land/r/g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja/tavernboard" }}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3 text-xs">
        <div class="rounded-lg border border-stone-800 bg-stone-900/80 px-3.5 py-2">
          <div class="text-stone-400">Active Testnet</div>
          <div class="mt-0.5 font-mono font-semibold text-emerald-400">
            {{ status?.chain_id || "onyx-1" }} · {{ status?.online ? "ONLINE" : "OFFLINE" }}
          </div>
        </div>
        <div class="rounded-lg border border-stone-800 bg-stone-900/80 px-3.5 py-2">
          <div class="text-stone-400">Onyx Block Height</div>
          <div class="mt-0.5 font-mono font-semibold text-amber-200">
            #{{ (status?.latest_block_height ?? 0).toLocaleString() }}
          </div>
        </div>
        <button
          type="button"
          class="rounded-lg border border-amber-500/50 bg-amber-500/15 px-4 py-2 font-semibold text-amber-200 hover:bg-amber-500/25 transition"
          @click="$emit('connect-adena')"
        >
          {{ walletAddr ? `${walletAddr.slice(0, 8)}...${walletAddr.slice(-5)}` : "Connect Adena Wallet" }}
        </button>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import type { ChainStatus } from "../types";

defineProps<{
  status: ChainStatus | null;
  walletAddr: string;
}>();

defineEmits<{
  (e: "connect-adena"): void;
}>();
</script>
