"""Tool layer: live tools (RPC + public APIs) behind one interface.

Mock mode (mock.py) implements the same interface from fixtures, so the
pipeline is identical online and offline.
"""
from __future__ import annotations

from . import abi
from .apis import ApiError, HttpClient
from .rpc import RpcClient


class LiveTools:
    def __init__(self, rpc: RpcClient, http: HttpClient):
        self.rpc = rpc
        self.http = http

    # --- RPC-backed reads -------------------------------------------------
    def get_code(self, address: str, step: str) -> str:
        return self.rpc.eth_get_code(address, step)

    def call(self, to: str, data: str, step: str,
             host_index: int | None = None) -> str:
        return self.rpc.eth_call(to, data, step, host_index=host_index)

    def token_meta(self, address: str, step: str) -> dict:
        meta: dict = {}
        meta["name"] = abi.decode_string(
            self.call(address, abi.call_data("name()"), step))
        meta["symbol"] = abi.decode_string(
            self.call(address, abi.call_data("symbol()"), step))
        meta["decimals"] = abi.decode_uint256(
            self.call(address, abi.call_data("decimals()"), step))
        meta["total_supply"] = abi.decode_uint256(
            self.call(address, abi.call_data("totalSupply()"), step))
        return meta

    def get_pair(self, token: str, step: str) -> str:
        data = abi.call_data(
            "getPair(address,address)",
            abi.encode_address(token), abi.encode_address(abi.WBNB))
        return abi.decode_address(
            self.call(abi.PANCAKE_V2_FACTORY, data, step))

    def pair_tokens(self, pair: str, step: str) -> tuple[str, str]:
        t0 = abi.decode_address(self.call(pair, abi.call_data("token0()"), step))
        t1 = abi.decode_address(self.call(pair, abi.call_data("token1()"), step))
        return t0, t1

    def reserves_on_host(self, pair: str, step: str,
                         host_index: int) -> tuple[int, int, int]:
        raw = self.call(pair, abi.call_data("getReserves()"), step,
                        host_index=host_index)
        return abi.decode_reserves(raw)

    def quote_sell(self, token: str, amount_in: int, step: str) -> list[int]:
        data = abi.get_amounts_out_data(amount_in, [token, abi.WBNB])
        raw = self.call(abi.PANCAKE_V2_ROUTER, data, step)
        return abi.decode_uint256_array(raw)

    # --- HTTP APIs ----------------------------------------------------------
    def sourcify(self, address: str, step: str) -> dict:
        url = (f"https://sourcify.dev/server/check-by-addresses"
               f"?addresses={address}&chainIds=56")
        body = self.http.get_json(url, step, "sourcify.lookup")
        if isinstance(body, list) and body:
            return body[0]
        return {}

    def dexscreener_pairs(self, address: str, step: str) -> dict:
        url = f"https://api.dexscreener.com/latest/dex/tokens/{address}"
        return self.http.get_json(url, step, "dexscreener.pairs")

    def honeypot(self, address: str, step: str) -> dict:
        url = (f"https://api.honeypot.is/v2/IsHoneypot"
               f"?address={address}&chainID=56")
        return self.http.get_json(url, step, "honeypot.check")

    def goplus(self, address: str, step: str) -> dict:
        url = (f"https://api.gopluslabs.io/api/v1/token_security/56"
               f"?contract_addresses={address}")
        body = self.http.get_json(url, step, "goplus.token_security")
        result = body.get("result") or {}
        # GoPlus keys results by lowercase address.
        for key, val in result.items():
            if key.lower() == address.lower():
                return val
        return {}
