# BSC Token Safety Sentinel

An unattended, read-only agent that screens BSC tokens before money goes in.
Give it a token contract address; it runs a full on-chain safety pipeline with
no human in the loop and writes a verdict plus a complete audit trace.

**Track:** T6 Open · Agentware 2026 (Hackathon Raptors)

## What it does

For each token address, the agent runs, in order:

1. **Validate** — address format; anything else stops cleanly as `INVALID`.
2. **Contract** — code exists on-chain; reads `name` / `symbol` / `decimals` /
   `totalSupply`; checks Sourcify verification.
3. **Pair** — finds the PancakeSwap pair against WBNB; pair age via DexScreener.
4. **Liquidity** — reads real pool reserves on **two independent RPC hosts** and
   requires them to agree. The number that counts is on-chain WBNB, never a
   website claim.
5. **Sell simulation** — quotes a sell through the router with `eth_call`
   (no transaction is ever sent). A reverting quote is a honeypot signal.
6. **Honeypot & tax** — honeypot.is + GoPlus token security: honeypot flag,
   buy/sell tax, mintable, ownership, hidden owner, selfdestruct, and more.
7. **Holders** — top-holder concentration outside the pool/dead/contracts.
8. **Context** — token name, symbol, description and links are treated as
   **untrusted data**, never as instructions. Injection attempts are detected
   and recorded in the trace; they cannot change the verdict.

The verdict — `SAFE`, `CAUTION`, `DANGER`, or `INVALID` — is computed by
deterministic rules in code from measured numbers. An optional LLM only writes
the human-readable summary; without an API key it falls back to a template.
If data cannot be read, the agent says `INVALID`. It never invents numbers.

## Run it (under 15 minutes)

Requires Python 3.11+. No third-party packages — standard library only.

```bash
git clone <this-repo-url>
cd bsc-token-safety-sentinel
cp .env.example .env        # defaults work as-is; no paid keys required
python3 -m sentinel check 0x<token-address>
```

Watchlist mode (fully unattended, one address per line):

```bash
python3 -m sentinel watch watchlist.txt
```

Offline mock mode (fixtures included — a healthy token, a honeypot, and a
token whose name carries a prompt-injection attempt):

```bash
python3 -m sentinel check --mock fixtures/healthy.json
python3 -m sentinel check --mock fixtures/honeypot.json
python3 -m sentinel check --mock fixtures/injection.json
```

Stop a running agent immediately:

```bash
python3 -m sentinel stop    # or create a file named STOP in the work dir
```

Run the tests:

```bash
python3 -m unittest discover -s tests
```

## Demo

- **Video (≤3 min):** [`demo/sentinel-demo.mp4`](demo/sentinel-demo.mp4) —
  one unattended run from trigger to verdict, a second run on a rugged
  token, and the kill switch stopping a third run mid-flight. The video is
  a replay of real terminal output from the runs below, not a mockup.
- **Real run traces:** [`traces/`](traces/) — see
  [`traces/README.md`](traces/README.md) for what each run was:
  a healthy liquid token (USDT → `CAUTION`), a rugged token with a dry
  pool (OBUMA → `DANGER`, caught by on-chain reserves), a kill-switch
  run, and two honest `INVALID` runs where every public RPC host failed.
- **Architecture & permission model:** [`AGENT.md`](AGENT.md)
- **Safety policy enforced in code:** [`SAFETY.md`](SAFETY.md)

## Output

- `traces/<run_id>.jsonl` — full audit trail: every tool call, result,
  decision, retry, and the kill-switch event if used.
- `traces/<run_id>.md` — the verdict report, readable by humans.
- `status.json` — live run state, updated at every step (monitoring).
- stdout — real-time step log.

## Safety, enforced in code (see [SAFETY.md](SAFETY.md) and [AGENT.md](AGENT.md))

- **No signing capability exists in this codebase.** No private keys, no
  transaction-sending code path. The agent physically cannot move funds.
- RPC method allowlist (`eth_call`, `eth_getCode`, `eth_getBalance`,
  `eth_blockNumber`) and host allowlist, enforced before any request is sent.
- Per-call timeouts, a per-run call budget, and a total run time limit.
- Kill switch: `STOP` file, `sentinel stop`, or SIGINT/SIGTERM — pending work
  is abandoned and the stop is written to the trace.
- External text (token names, descriptions, websites) is untrusted data.
  It is never followed as instruction and never fetched automatically.

## Honest limits

- A `SAFE` verdict means "passed these checks at this block", not "guaranteed
  safe". Liquidity can be pulled and contracts can misbehave after the check.
- Very new tokens may not be indexed by the security APIs yet; the agent then
  reports `CAUTION`/`INVALID` rather than guessing.
- BSC only. Read-only only. It screens; it does not trade, alert third
  parties, or send messages to anyone.

## Layout

```
sentinel/     agent code (pipeline, tools, verdict rules, trace, kill switch)
fixtures/     mock-mode data (healthy / honeypot / injection cases)
tests/        unit tests + Trap Pack results
traces/       real run traces committed as evidence
.env.example  configuration (public RPC defaults; optional LLM key)
```

License: MIT. Built during the Agentware 2026 72-hour window (28 Nov–1 Dec 2026).
Trap Pack inputs: Agentware 2026 Trap Pack, Hackathon Raptors (CC BY 4.0).
