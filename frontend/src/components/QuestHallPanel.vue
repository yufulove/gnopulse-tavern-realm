<template>
  <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
    <!-- Left 2 cols: Escrowed Quests -->
    <section class="lg:col-span-2 rounded-xl border border-stone-800 bg-stone-900/60 p-5">
      <div class="flex items-center justify-between mb-4">
        <div>
          <h2 class="text-base font-semibold text-amber-100">⚔️ On-Chain Escrowed Guild Quests</h2>
          <p class="text-xs text-stone-400">
            Secured by <code class="text-amber-300">cur.Previous().IsUserCall()</code> &amp; <code class="text-amber-300">banker.BankerTypeRealmSend</code>
          </p>
        </div>
        <span class="rounded border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 font-mono text-xs text-emerald-300">
          Source: {{ source }}
        </span>
      </div>

      <div class="space-y-3">
        <div
          v-for="q in quests"
          :key="q.id"
          class="rounded-lg border border-stone-800 bg-stone-950/80 p-4 hover:border-amber-700/50 transition"
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <span class="font-mono text-xs font-bold text-amber-400">#{{ q.id }}</span>
              <span
                class="rounded px-2 py-0.5 font-mono text-[11px] font-semibold"
                :class="
                  q.status === 'OPEN'
                    ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                    : q.status === 'AWARDED'
                    ? 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                    : 'bg-stone-700/40 text-stone-300'
                "
              >
                {{ q.status }}
              </span>
              <span class="rounded bg-stone-800 px-2 py-0.5 text-[11px] text-stone-300">{{ q.category }}</span>
            </div>
            <div class="font-mono text-sm font-bold text-amber-300">
              {{ (q.rewardUgnot / 1_000_000).toFixed(2) }} GNOT
            </div>
          </div>

          <h3 class="mt-2 text-sm font-semibold text-stone-100">{{ q.title }}</h3>
          <p class="mt-1 text-xs text-stone-400">{{ q.spec }}</p>

          <div class="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-stone-400">
            <span>Patron: {{ q.patron.slice(0, 12) }}... · Proofs: {{ q.proofCount }} · Deadline Blk #{{ q.deadlineHeight }}</span>
            <button
              v-if="q.status === 'OPEN'"
              type="button"
              class="rounded border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-amber-300 hover:bg-amber-500/20"
              @click="$emit('prefill-proof', q.id)"
            >
              Compose SubmitProof Tx →
            </button>
            <span v-else-if="q.winner" class="text-emerald-400">
              Winner: {{ q.winner.slice(0, 14) }}...
            </span>
          </div>
        </div>
      </div>
    </section>

    <!-- Right col: Soulbound Hunter Leaderboard & Live gnoweb Preview -->
    <section class="space-y-6">
      <div class="rounded-xl border border-stone-800 bg-stone-900/60 p-5">
        <h2 class="text-base font-semibold text-amber-100 mb-3">🏆 Soulbound Hunter Leaderboard</h2>
        <div v-if="hunters.length === 0" class="text-xs text-stone-400">No hunters ranked yet.</div>
        <div v-else class="space-y-2.5">
          <div
            v-for="h in hunters"
            :key="h.address"
            class="rounded-lg border border-stone-800 bg-stone-950 p-3 text-xs"
          >
            <div class="flex items-center justify-between">
              <span class="font-semibold text-amber-300">{{ h.rank }}</span>
              <span class="font-mono text-emerald-400">{{ h.xp }} XP</span>
            </div>
            <div class="mt-1 font-mono text-[11px] text-stone-400 truncate">{{ h.address }}</div>
            <div class="mt-1.5 flex justify-between text-[11px] text-stone-300">
              <span>Won: {{ h.questsWon }} · Endorsements: {{ h.endorsements }}</span>
              <span class="font-mono text-amber-200">{{ (h.earnedUgnot / 1_000_000).toFixed(2) }} GNOT</span>
            </div>
          </div>
        </div>
      </div>

      <div class="rounded-xl border border-stone-800 bg-stone-900/60 p-5">
        <div class="flex items-center justify-between mb-2">
          <h2 class="text-sm font-semibold text-amber-100">📜 Live ABCI <code class="text-amber-300">vm/qrender</code> Inspector</h2>
          <button
            type="button"
            class="text-[11px] font-mono text-amber-400 hover:underline"
            @click="$emit('probe-sys-users')"
          >
            Query r/sys/users ↗
          </button>
        </div>
        <pre class="max-h-56 overflow-auto rounded-lg border border-stone-800 bg-stone-950 p-3 text-[11px] font-mono text-stone-300 whitespace-pre-wrap">{{ qrenderMarkdown }}</pre>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import type { HunterItem, QuestItem } from "../types";

defineProps<{
  quests: QuestItem[];
  hunters: HunterItem[];
  source: string;
  qrenderMarkdown: string;
}>();

defineEmits<{
  (e: "prefill-proof", questId: number): void;
  (e: "probe-sys-users"): void;
}>();
</script>
