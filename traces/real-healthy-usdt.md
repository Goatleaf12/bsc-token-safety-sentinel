# BSC Token Safety Sentinel — run 20261127T231026Z_55d398

- **Token:** Tether USD (USDT)
- **Address:** `0x55d398326f99059ff775485246999027b3197955`
- **Verdict:** **CAUTION**

Token Tether USD (USDT) at 0x55d398326f99059ff775485246999027b3197955 screened as **CAUTION**. Real pool liquidity: 15174.8953 WBNB. Reasons: supply is mintable; ownership not renounced. This is a risk screen at one block, not a guarantee of safety.

## Why

- supply is mintable
- ownership not renounced

## Measured findings

| Check | Result |
| --- | --- |
| Contract code bytes | 4413 |
| Decimals / total supply | 18 / 9184991536506259764116723649 |
| Sourcify verified | — (unavailable: sourcify.lookup failed: Remote end closed connection without response) |
| PancakeSwap pair (vs WBNB) | `0x16b9a82891338f9ba80e2d6970fdda79d1eb0dae` |
| Pair age (hours) | — |
| Real WBNB liquidity (2 hosts agree) | 15174.8953 |
| Sell simulation (1 token → WBNB) | ok=True, out=0.00180395 |
| Honeypot | False |
| Buy / sell tax % | 0.0 / 0.0 |
| Mintable / open source | True / True |
| Top holder outside pool | 15.9% |
| Injection patterns in external text | 0 |

## Honest limits

A SAFE verdict means "passed these checks at this block", not "guaranteed
safe". Liquidity can be pulled and contracts can misbehave after the check.
Full audit trail: `traces/20261127T231026Z_55d398.jsonl`.
