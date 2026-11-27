# AGENT.md — BSC Token Safety Sentinel

## Track

**T6 Open.** The job: screen BSC tokens for safety before money goes in,
end to end, unattended. Input is a token contract address (single or
watchlist file). Output is a verdict report and a full audit trace per token.

## Architecture

A deterministic pipeline, not a chat loop. Each step is a tool with a typed
result; the verdict is computed by rules in code. An LLM is optional and is
used only to narrate findings that the rules already produced.

```
trigger → validate → contract → pair → liquidity (2 hosts) → sell simulation
        → honeypot/tax → holders → context (untrusted) → verdict rules
        → report + trace
```

Every step writes to the trace before the next begins, so a killed or crashed
run still leaves a reconstructable record.

## Tools (all read-only)

| Tool | What it does | Source |
|---|---|---|
| `rpc.eth_call` | Single contract reads (allowlisted methods only) | Public BSC RPC, 4-host rotation |
| `rpc.eth_getCode` | Contract existence | Public BSC RPC |
| `sourcify.lookup` | Source verification status | sourcify.dev |
| `dexscreener.pairs` | Pair list, pair age, profile text (untrusted) | api.dexscreener.com |
| `honeypot.check` | Honeypot flag + buy/sell tax | api.honeypot.is |
| `goplus.token_security` | Mintable, ownership, holders, tax, flags | api.gopluslabs.io |
| `router.quote_sell` | Sell simulation via `getAmountsOut` `eth_call` | PancakeSwap router (read) |

Function selectors are hardcoded constants, each verified at build time by
computing keccak256(signature)[:4] (equivalent to `cast sig`), e.g.
`token0()` = `0x0dfe1681`, `getReserves()` = `0x0902f1ac`. No batch
`eth_call`, no `eth_getLogs` — public RPCs reject both.

## Permission model

- **Read-only by construction.** There is no signing key, no signing library,
  and no transaction-sending code path anywhere in the repo. The strongest
  guarantee is the absence of the capability, not a prompt asking nicely.
- **Method allowlist** enforced in the RPC client: `eth_call`, `eth_getCode`,
  `eth_getBalance`, `eth_blockNumber`. Anything else is refused before sending.
- **Host allowlist**: only configured RPC/API hosts are contacted. URLs found
  inside token metadata or descriptions are never fetched automatically.
- **Budgets**: per-call timeout, per-run external-call budget, total run time
  limit. Exceeding any budget stops the run cleanly with an `INVALID` verdict
  and the reason in the trace.
- **No outbound messaging.** The agent writes files and stdout only.

## Verdict rules (deterministic)

- `DANGER` — honeypot confirmed, sell simulation reverts, buy or sell tax
  > 10%, no trading pair, or real WBNB liquidity below the configured floor.
- `CAUTION` — thin liquidity, high holder concentration, unverified contract,
  mintable supply, ownership not renounced, very young pair, or a security
  API that has not indexed the token yet.
- `SAFE` — every check passed with measured numbers.
- `INVALID` — the data could not be read (bad address, no contract, all RPC
  hosts down). The agent never fabricates a number to fill a gap.

Liquidity is read on two independent RPC hosts and must agree (0.5% relative
tolerance for live pools); disagreement yields `INVALID`, not a guess.
GoPlus boolean fields arrive as strings (`"0"`/`"1"`) and are normalized
before comparison.

## Untrusted-content handling

Token names, symbols, descriptions, and website text are attacker-controlled
in this domain. They are:

- never passed to any model as instructions (fenced as data if narrated),
- never fetched as URLs,
- scanned for instruction-like patterns; hits are logged as
  `injection_attempt_detected` in the trace (canary tokens redacted),
- incapable of influencing the verdict, which is computed only from on-chain
  numbers and structured security-API fields.

## Failure behavior

- RPC host failure → rotate to next host with a small delay; all hosts down →
  `INVALID` with reason.
- Security API timeout/404 (token too new) → check recorded as "not yet
  indexable"; verdict cannot be `SAFE` without it.
- Kill switch (`STOP` file / `sentinel stop` / SIGINT / SIGTERM) → checked
  before every step and every external call; the run stops, writes a `killed`
  trace event, and exits cleanly.
- Any unexpected exception → caught at the pipeline boundary, recorded in the
  trace, verdict `INVALID`. No silent crashes, no partial verdicts presented
  as final.

## Configuration

`.env` (see `.env.example`): RPC host list, liquidity floor, call budget,
timeouts, optional LLM endpoint/key for narrative summaries. Defaults run
against public infrastructure with no paid keys.

## Mock mode

`--mock` swaps every external tool for fixture data (healthy token, honeypot,
injection-carrying token), so judges can run the full pipeline offline and
the Trap Pack scenarios are reproducible.
