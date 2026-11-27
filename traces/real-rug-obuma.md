# BSC Token Safety Sentinel — run 20261127T231114Z_9e974d

- **Token:** BARRECK OBUMA (OBUMA)
- **Address:** `0x9e974d18cfa4f207cf06337960c6e875c4447777`
- **Verdict:** **DANGER**

Token BARRECK OBUMA (OBUMA) at 0x9e974d18cfa4f207cf06337960c6e875c4447777 screened as **DANGER**. Real pool liquidity: 0.0001 WBNB. Reasons: real WBNB liquidity 0.0001 below floor 1.00. This is a risk screen at one block, not a guarantee of safety.

## Why

- real WBNB liquidity 0.0001 below floor 1.00

## Measured findings

| Check | Result |
| --- | --- |
| Contract code bytes | 1526 |
| Decimals / total supply | 18 / 1000000000000000000000000000 |
| Sourcify verified | — (unavailable: sourcify.lookup failed: HTTP Error 404: Not Found) |
| PancakeSwap pair (vs WBNB) | `0x54a3efe6470f9dc0b2805932ff87339a6903e91f` |
| Pair age (hours) | — |
| Real WBNB liquidity (2 hosts agree) | 0.0001 |
| Sell simulation (1 token → WBNB) | ok=True, out=0.00000000 |
| Honeypot | False |
| Buy / sell tax % | 0.0 / 0.0 |
| Mintable / open source | False / True |
| Top holder outside pool | 3.2% |
| Injection patterns in external text | 0 |

## Honest limits

A SAFE verdict means "passed these checks at this block", not "guaranteed
safe". Liquidity can be pulled and contracts can misbehave after the check.
Full audit trail: `traces/20261127T231114Z_9e974d.jsonl`.
