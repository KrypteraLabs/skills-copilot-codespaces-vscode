export type MockAlert = {
  title: string;
  wallet: string;
  time: string;
  severity: "high" | "medium" | "low";
  classification: "Confirmed event" | "Suspected risk";
  network: string;
  reference: string;
  symbol: string;
};

export const alerts: MockAlert[] = [
  {
    title: "Unlimited token approval observed",
    wallet: "0x71C…a82F",
    time: "4 min ago",
    severity: "high",
    classification: "Confirmed event",
    network: "Base Sepolia",
    reference: "0x71c8d2a9",
    symbol: "⌁",
  },
  {
    title: "Unexpected proxy implementation",
    wallet: "0x3e1…4B11",
    time: "18 min ago",
    severity: "high",
    classification: "Suspected risk",
    network: "Base",
    reference: "0x3e10f691",
    symbol: "⬡",
  },
  {
    title: "Contract ownership changed",
    wallet: "0xA19…e004",
    time: "42 min ago",
    severity: "medium",
    classification: "Confirmed event",
    network: "Base Sepolia",
    reference: "0xa190045e",
    symbol: "⌘",
  },
  {
    title: "Abnormal transaction frequency",
    wallet: "0x5D2…cA70",
    time: "1 hr ago",
    severity: "medium",
    classification: "Suspected risk",
    network: "Base",
    reference: "0x5d2e1359",
    symbol: "⌁",
  },
  {
    title: "ERC-20 transfer monitored",
    wallet: "0x71C…a82F",
    time: "2 hr ago",
    severity: "low",
    classification: "Confirmed event",
    network: "Base Sepolia",
    reference: "0x71c8d2b0",
    symbol: "↗",
  },
  {
    title: "NFT operator permission enabled",
    wallet: "0xA19…e004",
    time: "3 hr ago",
    severity: "medium",
    classification: "Confirmed event",
    network: "Base Sepolia",
    reference: "0xa19004cf",
    symbol: "◈",
  },
];

export const transactions = [
  {
    hash: "0x71c8…a82f",
    time: "Today, 10:42:18",
    kind: "Approval",
    kindClass: "approval",
    wallet: "0x71C…a82F",
    value: "—",
    status: "Confirmed event",
    statusClass: "confirmed",
  },
  {
    hash: "0x3e10…4b11",
    time: "Today, 10:28:04",
    kind: "Contract call",
    kindClass: "contract-call",
    wallet: "0x3e1…4B11",
    value: "0.42 ETH",
    status: "Suspected risk",
    statusClass: "suspected",
  },
  {
    hash: "0xa190…e004",
    time: "Today, 09:56:31",
    kind: "Ownership",
    kindClass: "ownership",
    wallet: "0xA19…e004",
    value: "—",
    status: "Confirmed event",
    statusClass: "confirmed",
  },
  {
    hash: "0x5d2e…ca70",
    time: "Today, 09:14:52",
    kind: "Transfer",
    kindClass: "transfer",
    wallet: "0x5D2…cA70",
    value: "1,250 USDC",
    status: "Confirmed event",
    statusClass: "confirmed",
  },
];

export const approvals = [
  {
    token: "USD Coin",
    tokenSymbol: "$",
    tokenClass: "token-blue",
    network: "Base Sepolia",
    spender: "0x71C…8A11",
    state: "Review",
    stateClass: "needs-review",
  },
  {
    token: "Wrapped Ether",
    tokenSymbol: "◉",
    tokenClass: "token-purple",
    network: "Base",
    spender: "0x4A2…1E09",
    state: "Limited",
    stateClass: "limited",
  },
  {
    token: "Kryptera Test",
    tokenSymbol: "K",
    tokenClass: "token-red",
    network: "Base Sepolia",
    spender: "0x2F1…B790",
    state: "Review",
    stateClass: "needs-review",
  },
];
