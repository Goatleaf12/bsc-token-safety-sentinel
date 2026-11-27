"""Read-only BSC RPC client.

Guardrails enforced here, in code:
- Method allowlist: eth_call, eth_getCode, eth_getBalance, eth_blockNumber.
  Anything else is refused before a request is built. There is no
  eth_sendRawTransaction path anywhere in this codebase.
- Host allowlist: only configured hosts are contacted.
- Single calls only (public RPCs reject batches).
- Kill switch checked before every call; per-call timeout; rotation
  across hosts with a small delay; bounded retries.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from .kill import KillSwitch

ALLOWED_METHODS = {"eth_call", "eth_getCode", "eth_getBalance", "eth_blockNumber"}


class RpcError(Exception):
    pass


class BudgetExceeded(Exception):
    pass


class RpcClient:
    def __init__(self, hosts: list[str], timeout_s: float, delay_s: float,
                 kill: KillSwitch, tracer, max_calls: int):
        self.hosts = hosts
        self.timeout_s = timeout_s
        self.delay_s = delay_s
        self.kill = kill
        self.tracer = tracer
        self.max_calls = max_calls
        self._next_host = 0

    def _spend_call(self) -> None:
        if self.tracer.calls_used >= self.max_calls:
            raise BudgetExceeded(f"call budget exceeded ({self.max_calls})")
        self.tracer.calls_used += 1

    def call(self, method: str, params: list, step: str,
             host_index: int | None = None) -> str:
        """One JSON-RPC call. Rotates hosts on failure unless host_index pins one."""
        if method not in ALLOWED_METHODS:
            raise RpcError(f"method not allowlisted: {method}")
        self.kill.check()
        self._spend_call()
        payload = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode()
        order = (
            [host_index] * 3 if host_index is not None
            else [(self._next_host + i) % len(self.hosts) for i in range(len(self.hosts))]
        )
        last_err = ""
        for idx in order:
            self.kill.check()  # re-check before every host attempt
            host = self.hosts[idx]
            started = time.monotonic()
            try:
                req = urllib.request.Request(
                    host, data=payload,
                    headers={"Content-Type": "application/json",
                             "User-Agent": "bsc-token-safety-sentinel/1.0"},
                )
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    body = json.loads(resp.read().decode())
                latency = int((time.monotonic() - started) * 1000)
                if "error" in body:
                    msg = str(body["error"])[:300]
                    self.tracer.event(step, "tool_result", tool=f"rpc.{method}",
                                      host=host, ok=False, error=msg,
                                      latency_ms=latency)
                    raise RpcError(f"rpc error from {host}: {msg}")
                result = body.get("result")
                self.tracer.event(step, "tool_result", tool=f"rpc.{method}",
                                  host=host, ok=True,
                                  result_summary=str(result)[:120],
                                  latency_ms=latency)
                self._next_host = (idx + 1) % len(self.hosts)
                if self.delay_s:
                    time.sleep(self.delay_s)
                return result
            except RpcError:
                raise
            except Exception as exc:  # connection/timeout/HTTP: rotate/retry
                last_err = f"{type(exc).__name__}: {exc}"[:300]
                self.tracer.event(step, "tool_result", tool=f"rpc.{method}",
                                  host=host, ok=False, error=last_err)
                if self.delay_s:
                    time.sleep(self.delay_s)
                continue
        raise RpcError(f"all RPC hosts failed for {method}: {last_err}")

    def eth_call(self, to: str, data: str, step: str,
                 host_index: int | None = None) -> str:
        return self.call("eth_call", [{"to": to, "data": data}, "latest"],
                         step, host_index=host_index)

    def eth_get_code(self, address: str, step: str) -> str:
        return self.call("eth_getCode", [address, "latest"], step)
