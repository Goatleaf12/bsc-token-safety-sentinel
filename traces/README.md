# Run traces — evidence

Every run writes a full JSONL audit trail (`<run_id>.jsonl`) and a
human-readable verdict report (`<run_id>.md`). Traces contain only public
on-chain data: contract addresses, measured numbers, tool results, and
verdict decisions. No credentials, no private data.

## Real mainnet runs (BSC, read-only)

### `real-healthy-usdt.jsonl` / `.md` — healthy liquid token

- **Token:** Tether USD (USDT) `0x55d398326f99059fF775485246999027B3197955`
- **Run:** 2026-11-27T23:10:26Z (run id `20261127T231026Z_55d398`)
- **Command:** `python3 -m sentinel check 0x55d398326f99059fF775485246999027B3197955`
- **Verdict:** `CAUTION` — real pool liquidity 15,174.8953 WBNB (two RPC
  hosts agree), sell simulation OK, no honeypot, 0% tax; caution only
  because supply is mintable and ownership is not renounced.

### `real-rug-obuma.jsonl` / `.md` — rugged token, dry pool

- **Token:** BARRECK OBUMA (OBUMA) `0x9e974d18cfa4f207cf06337960c6e875c4447777`
- **Run:** 2026-11-27T23:11:14Z (run id `20261127T231114Z_9e974d`)
- **Command:** `python3 -m sentinel check 0x9e974d18cfa4f207cf06337960c6e875c4447777`
- **Verdict:** `DANGER` — real WBNB liquidity 0.0001 (two RPC hosts agree),
  below the 1.00 WBNB floor. This token's liquidity was pulled (a rug
  recorded by our degen radar); aggregator pages still showed stale
  "alive" figures, but the on-chain reserves the agent reads are dry.
  Note: honeypot.is/GoPlus reported no honeypot and 0% tax — the verdict
  came from measured on-chain liquidity, not from any website claim.

### `real-killswitch-usdt.jsonl` — kill switch mid-run

- **Token:** USDT (same address as above)
- **Run:** 2026-11-27T23:14:13Z (run id `20261127T231413Z_55d398`)
- **Commands:** `python3 -m sentinel check 0x55d398...` in one terminal,
  then `python3 -m sentinel stop` ~10 s later in another.
- **Result:** run stopped cleanly (exit code 130); `status.json` state
  `killed`; the trace ends with the `killed` event and no tool calls
  after it.

## Other committed traces

- `20261127T1814*` / `20261127T1815*` / `20261127T1816*` — starter-build
  runs from the first hours of the window: mock fixtures (healthy /
  honeypot / injection), a first live USDT run, and a kill-switch test.
- `20261127T231222Z_bb4cdb` — WBNB itself: correctly `DANGER` because
  there is no PancakeSwap pair of WBNB against WBNB and the sell quote
  reverts (`IDENTICAL_ADDRESSES`). An honest edge case, kept as-is.
- `20261127T231318Z_55d398` and `20261127T231338Z_55d398` — two runs
  where every public RPC host failed mid-check (connection resets);
  the agent returned `INVALID` with the failure recorded in the trace
  instead of inventing numbers. Kept as reliability evidence.
