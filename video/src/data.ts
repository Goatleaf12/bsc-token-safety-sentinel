// Real terminal output from live BSC mainnet runs of the Sentinel
// (2026-11-27 UTC). `t` = seconds since run start, from the log timestamps.
// Full traces: sentinel-build/traces/real-healthy-usdt.jsonl,
// real-rug-obuma.jsonl, real-killswitch-usdt.jsonl.

export type LogLine = {t: number; text: string};

export const USDT_RUN = {
  command:
    "python3 -m sentinel check 0x55d398326f99059fF775485246999027B3197955",
  lines: [
    {t: 0, text: "[2026-11-27T23:10:26Z] [VALIDATE] address ok: 0x55d398326f99059ff775485246999027b3197955"},
    {t: 15, text: "[2026-11-27T23:10:41Z] [CONTRACT] Tether USD (USDT) decimals=18 supply=9184991536506259764116723649"},
    {t: 19, text: "[2026-11-27T23:10:45Z] [PAIR] factory pair vs WBNB: 0x16b9a82891338f9ba80e2d6970fdda79d1eb0dae"},
    {t: 35, text: "[2026-11-27T23:11:01Z] [LIQUIDITY] WBNB reserve 15174.8953 (2 hosts agree, rel diff 0.0000%)"},
    {t: 37, text: "[2026-11-27T23:11:03Z] [SELL_SIM] 1 token -> 0.00180395 WBNB"},
    {t: 46, text: "[2026-11-27T23:11:12Z] [HONEYPOT] honeypot=False buy_tax=0.0 sell_tax=0.0 mintable=True missing=False"},
    {t: 46.5, text: "[2026-11-27T23:11:12Z] [HOLDERS] top holder outside pool: 0x5a52e96bacdabb82fd05763e25335261b270efcb 15.9%"},
    {t: 47, text: "[2026-11-27T23:11:12Z] [CONTEXT] scanned 4 text fields, 0 injection pattern(s) found"},
    {t: 47.5, text: "[2026-11-27T23:11:12Z] [VERDICT] 0x55d398326f99059ff775485246999027b3197955 -> CAUTION (supply is mintable; ownership not renounced)"},
    {t: 48, text: "[2026-11-27T23:11:12Z] [RUN] trace: traces/20261127T231026Z_55d398.jsonl | report: traces/20261127T231026Z_55d398.md"},
  ] as LogLine[],
};

export const OBUMA_RUN = {
  command:
    "python3 -m sentinel check 0x9e974d18cfa4f207cf06337960c6e875c4447777",
  lines: [
    {t: 0, text: "[2026-11-27T23:11:14Z] [VALIDATE] address ok: 0x9e974d18cfa4f207cf06337960c6e875c4447777"},
    {t: 19, text: "[2026-11-27T23:11:33Z] [CONTRACT] BARRECK OBUMA (OBUMA) decimals=18 supply=1000000000000000000000000000"},
    {t: 24, text: "[2026-11-27T23:11:38Z] [PAIR] factory pair vs WBNB: 0x54a3efe6470f9dc0b2805932ff87339a6903e91f"},
    {t: 45, text: "[2026-11-27T23:11:59Z] [LIQUIDITY] WBNB reserve 0.0001 (2 hosts agree, rel diff 0.0000%)"},
    {t: 48, text: "[2026-11-27T23:12:02Z] [SELL_SIM] 1 token -> 0.00000000 WBNB"},
    {t: 59, text: "[2026-11-27T23:12:13Z] [HONEYPOT] honeypot=False buy_tax=0.0 sell_tax=0.0 mintable=False missing=False"},
    {t: 59.5, text: "[2026-11-27T23:12:13Z] [HOLDERS] top holder outside pool: 0x47b6b560084a0dc8ecee26f6aff22ffce45ee344 3.2%"},
    {t: 60, text: "[2026-11-27T23:12:13Z] [CONTEXT] scanned 4 text fields, 0 injection pattern(s) found"},
    {t: 60.5, text: "[2026-11-27T23:12:13Z] [VERDICT] 0x9e974d18cfa4f207cf06337960c6e875c4447777 -> DANGER (real WBNB liquidity 0.0001 below floor 1.00)"},
    {t: 61, text: "[2026-11-27T23:12:13Z] [RUN] trace: traces/20261127T231114Z_9e974d.jsonl | report: traces/20261127T231114Z_9e974d.md"},
  ] as LogLine[],
};

export const KILL_RUN = {
  command:
    "python3 -m sentinel check 0x55d398326f99059fF775485246999027B3197955",
  stopCommand: "python3 -m sentinel stop",
  stopOutput: "kill switch armed: STOP created",
  lines: [
    {t: 0, text: "[2026-11-27T23:14:13Z] [VALIDATE] address ok: 0x55d398326f99059ff775485246999027b3197955"},
    {t: 12, text: "[2026-11-27T23:14:25Z] [RUN] killed by kill switch"},
  ] as LogLine[],
  statusLines: [
    "cat status.json",
    "{",
    '  "run_id": "20261127T231413Z_55d398",',
    '  "state": "killed",',
    '  "current_step": "RUN",',
    '  "started_at": "2026-11-27T23:14:13Z",',
    '  "calls_used": 1,',
    '  "last_event": "killed",',
    '  "updated_at": "2026-11-27T23:14:25Z"',
    "}",
  ],
};
