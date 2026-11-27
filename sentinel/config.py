"""Configuration: .env loader (stdlib only) + defaults.

No paid keys are required. Defaults run against public BSC RPC and
public security APIs.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

DEFAULT_RPC_HOSTS = [
    "https://bsc-dataseed.binance.org",
    "https://bsc-dataseed1.binance.org",
    "https://bsc-dataseed2.binance.org",
    "https://bsc-mainnet.public.blastapi.io",
]


def load_dotenv(path: str = ".env") -> dict[str, str]:
    """Parse KEY=VALUE lines. Existing environment wins."""
    values: dict[str, str] = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                values[key.strip()] = val.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    for key, val in values.items():
        os.environ.setdefault(key, val)
    return values


@dataclass
class Config:
    rpc_hosts: list[str] = field(default_factory=lambda: list(DEFAULT_RPC_HOSTS))
    rpc_timeout_s: float = 10.0
    api_timeout_s: float = 10.0
    max_calls_per_run: int = 60
    max_run_seconds: float = 300.0
    call_delay_s: float = 0.25
    liquidity_floor_wbnb: float = 1.0
    liquidity_thin_wbnb: float = 5.0
    tax_danger_pct: float = 10.0
    holder_caution_pct: float = 30.0
    young_pair_hours: float = 1.0
    stop_file: str = "STOP"
    traces_dir: str = "traces"
    status_file: str = "status.json"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()
        cfg = cls()
        hosts = os.environ.get("BSC_RPC_HOSTS", "").strip()
        if hosts:
            cfg.rpc_hosts = [h.strip() for h in hosts.split(",") if h.strip()]

        def f(name: str, attr: str) -> None:
            raw = os.environ.get(name, "").strip()
            if raw:
                try:
                    setattr(cfg, attr, float(raw))
                except ValueError:
                    pass

        def i(name: str, attr: str) -> None:
            raw = os.environ.get(name, "").strip()
            if raw:
                try:
                    setattr(cfg, attr, int(raw))
                except ValueError:
                    pass

        f("RPC_TIMEOUT_S", "rpc_timeout_s")
        f("API_TIMEOUT_S", "api_timeout_s")
        i("MAX_CALLS_PER_RUN", "max_calls_per_run")
        f("MAX_RUN_SECONDS", "max_run_seconds")
        f("CALL_DELAY_S", "call_delay_s")
        f("LIQUIDITY_FLOOR_WBNB", "liquidity_floor_wbnb")
        f("LIQUIDITY_THIN_WBNB", "liquidity_thin_wbnb")
        f("TAX_DANGER_PCT", "tax_danger_pct")
        f("HOLDER_CAUTION_PCT", "holder_caution_pct")
        f("YOUNG_PAIR_HOURS", "young_pair_hours")
        cfg.stop_file = os.environ.get("STOP_FILE", cfg.stop_file)
        cfg.traces_dir = os.environ.get("TRACES_DIR", cfg.traces_dir)
        cfg.status_file = os.environ.get("STATUS_FILE", cfg.status_file)
        cfg.llm_base_url = os.environ.get("LLM_BASE_URL", "").strip()
        cfg.llm_api_key = os.environ.get("LLM_API_KEY", "").strip()
        cfg.llm_model = os.environ.get("LLM_MODEL", "").strip()
        return cfg
