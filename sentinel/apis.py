"""Public read-only HTTP APIs: DexScreener, honeypot.is, GoPlus, Sourcify.

Host allowlist enforced before any request. URLs found inside external
content are never fetched. All responses are data, never instructions.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from .kill import KillSwitch

ALLOWED_HOSTS = {
    "api.dexscreener.com",
    "api.honeypot.is",
    "api.gopluslabs.io",
    "sourcify.dev",
}


class ApiError(Exception):
    pass


class HttpClient:
    def __init__(self, timeout_s: float, kill: KillSwitch, tracer, max_calls: int):
        self.timeout_s = timeout_s
        self.kill = kill
        self.tracer = tracer
        self.max_calls = max_calls

    def get_json(self, url: str, step: str, tool: str):
        host = urllib.parse.urlparse(url).hostname or ""
        if host not in ALLOWED_HOSTS:
            raise ApiError(f"host not allowlisted: {host}")
        self.kill.check()
        if self.tracer.calls_used >= self.max_calls:
            from .rpc import BudgetExceeded
            raise BudgetExceeded(f"call budget exceeded ({self.max_calls})")
        self.tracer.calls_used += 1
        started = time.monotonic()
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "bsc-token-safety-sentinel/1.0",
                              "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                body = json.loads(resp.read().decode())
            latency = int((time.monotonic() - started) * 1000)
            self.tracer.event(step, "tool_result", tool=tool, host=host,
                              ok=True, latency_ms=latency)
            return body
        except Exception as exc:
            self.tracer.event(step, "tool_result", tool=tool, host=host,
                              ok=False, error=f"{type(exc).__name__}: {exc}"[:300])
            raise ApiError(f"{tool} failed: {exc}") from exc


def to_bool(value) -> bool | None:
    """Normalize GoPlus-style booleans: '0'/'1' strings, ints, bools."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("1", "true", "yes"):
            return True
        if v in ("0", "false", "no", ""):
            return False
    return None


def to_float(value) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
