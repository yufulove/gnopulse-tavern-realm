export interface ChainStatus {
  online: boolean;
  chain_id: string;
  moniker: string;
  latest_block_height: number;
  latest_block_time: string;
  rpc_url: string;
  pkg_path: string;
  deployed: boolean;
  deploy_tx_hash: string | null;
  deployer: string;
}

export interface QuestItem {
  id: number;
  patron: string;
  title: string;
  category: string;
  spec: string;
  rewardUgnot: number;
  createdHeight: number;
  deadlineHeight: number;
  status: "OPEN" | "AWARDED" | "RECLAIMED";
  winner: string;
  proofCount: number;
}

export interface HunterItem {
  address: string;
  rank: string;
  xp: number;
  questsWon: number;
  proofsSubmitted: number;
  endorsements: number;
  earnedUgnot: number;
}

export interface TavernState {
  source: string;
  pkgPath: string;
  totalQuests: number;
  activeEscrowedUgnot: number;
  totalPaidUgnot: number;
  guildTreasuryUgnot: number;
  quests: QuestItem[];
  hunters: HunterItem[];
  homeMarkdown: string;
  manifest?: {
    deployed: boolean;
    deployTxHash?: string | null;
    seedTransactions?: Array<{ step: string; txHash: string }>;
  };
}

export interface ComposedTx {
  pkg_path: string;
  func: string;
  send: string;
  adena_do_contract: Record<string, unknown>;
  gnokey_cli: string;
}
