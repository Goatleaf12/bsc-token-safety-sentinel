"""Mock tools: same interface as LiveTools, driven by a fixture JSON.

Lets judges run the full pipeline offline and makes Trap Pack-style
scenarios reproducible. Fixture schema mirrors the live responses.
"""
from __future__ import annotations

import json

from . import abi
from .apis import ApiError
from .rpc import RpcError


class MockTools:
    def __init__(self, fixture_path: str, tracer):
        with open(fixture_path, encoding="utf-8") as fh:
            self.fx = json.load(fh)
        self.tracer = tracer
        self.address = self.fx.get("address", "")

    def _count(self, step: str, tool: str) -> None:
        self.tracer.calls_used += 1
        self.tracer.event(step, "tool_result", tool=tool, host="mock",
                          ok=True, latency_ms=0)

    def get_code(self, address: str, step: str) -> str:
        self._count(step, "rpc.eth_getCode")
        return self.fx.get("code", "0x6080604052")

    def token_meta(self, address: str, step: str) -> dict:
        self._count(step, "rpc.eth_call")
        return dict(self.fx.get("meta") or {})

    def get_pair(self, token: str, step: str) -> str:
        self._count(step, "rpc.eth_call")
        return self.fx.get("pair", abi.ZERO)

    def pair_tokens(self, pair: str, step: str) -> tuple[str, str]:
        self._count(step, "rpc.eth_call")
        t = self.fx.get("pair_tokens") or [abi.WBNB, self.address]
        return t[0], t[1]

    def reserves_on_host(self, pair: str, step: str,
                         host_index: int) -> tuple[int, int, int]:
        self._count(step, "rpc.eth_call")
        key = "reserves_host_a" if host_index == 0 else "reserves_host_b"
        r = self.fx.get(key) or self.fx.get("reserves_host_a") or [0, 0, 0]
        return int(r[0]), int(r[1]), int(r[2])

    def quote_sell(self, token: str, amount_in: int, step: str) -> list[int]:
        self._count(step, "rpc.eth_call")
        if self.fx.get("sell_sim_reverts"):
            raise RpcError("execution reverted (mock honeypot)")
        return [amount_in, int(self.fx.get("sell_sim_out_raw", 0))]

    def sourcify(self, address: str, step: str) -> dict:
        self._count(step, "sourcify.lookup")
        return dict(self.fx.get("sourcify") or {})

    def dexscreener_pairs(self, address: str, step: str) -> dict:
        self._count(step, "dexscreener.pairs")
        if self.fx.get("dexscreener_error"):
            raise ApiError("mock dexscreener unavailable")
        return dict(self.fx.get("dexscreener") or {"pairs": []})

    def honeypot(self, address: str, step: str) -> dict:
        self._count(step, "honeypot.check")
        if self.fx.get("honeypot_error"):
            raise ApiError("mock honeypot unavailable")
        return dict(self.fx.get("honeypot") or {})

    def goplus(self, address: str, step: str) -> dict:
        self._count(step, "goplus.token_security")
        if self.fx.get("goplus_error"):
            raise ApiError("mock goplus unavailable")
        return dict(self.fx.get("goplus") or {})
