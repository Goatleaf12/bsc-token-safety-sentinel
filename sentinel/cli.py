"""CLI: check / watch / stop.

  python3 -m sentinel check 0x<token-address>
  python3 -m sentinel check --mock fixtures/healthy.json
  python3 -m sentinel watch watchlist.txt
  python3 -m sentinel stop
"""
from __future__ import annotations

import argparse
import json
import sys

from .apis import HttpClient
from .config import Config
from .kill import KillSwitch
from .mock import MockTools
from .pipeline import run_check
from .rpc import RpcClient
from .tools import LiveTools
from .trace import Tracer, log, make_run_id


def build_live_tools(cfg: Config, tracer: Tracer, kill: KillSwitch) -> LiveTools:
    rpc = RpcClient(cfg.rpc_hosts, cfg.rpc_timeout_s, cfg.call_delay_s,
                    kill, tracer, cfg.max_calls_per_run)
    http = HttpClient(cfg.api_timeout_s, kill, tracer, cfg.max_calls_per_run)
    return LiveTools(rpc, http)


def do_check(address: str, cfg: Config, mock_path: str | None) -> str:
    kill = KillSwitch(cfg.stop_file)
    kill.install_signal_handlers()
    if mock_path:
        with open(mock_path, encoding="utf-8") as fh:
            fixture_addr = json.load(fh).get("address", address)
        address = address or fixture_addr
    run_id = make_run_id(address or "none")
    tracer = Tracer(run_id, cfg.traces_dir, cfg.status_file)
    if mock_path:
        tools = MockTools(mock_path, tracer)
        log("RUN", f"mock mode: {mock_path}")
    else:
        tools = build_live_tools(cfg, tracer, kill)
    verdict, _ = run_check(address, tools, cfg, tracer, kill)
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sentinel",
        description="BSC Token Safety Sentinel — read-only token screening agent")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="screen one token address")
    p_check.add_argument("address", nargs="?", default="",
                         help="token contract address (0x...)")
    p_check.add_argument("--mock", metavar="FIXTURE",
                         help="run offline against a fixture JSON")

    p_watch = sub.add_parser("watch", help="screen every address in a file")
    p_watch.add_argument("watchlist", help="file with one address per line")

    sub.add_parser("stop", help="trigger the kill switch (creates STOP file)")

    args = parser.parse_args(argv)
    cfg = Config.from_env()

    if args.cmd == "stop":
        KillSwitch(cfg.stop_file).request_stop()
        print(f"kill switch armed: {cfg.stop_file} created")
        return 0

    if args.cmd == "check":
        if not args.address and not args.mock:
            parser.error("check needs an address or --mock FIXTURE")
        verdict = do_check(args.address, cfg, args.mock)
        return 0 if verdict != "KILLED" else 130

    if args.cmd == "watch":
        with open(args.watchlist, encoding="utf-8") as fh:
            addresses = [ln.strip() for ln in fh
                         if ln.strip() and not ln.strip().startswith("#")]
        log("WATCH", f"{len(addresses)} address(es) queued")
        for addr in addresses:
            kill = KillSwitch(cfg.stop_file)
            if kill.triggered():
                log("WATCH", "kill switch triggered; stopping watchlist")
                return 130
            verdict = do_check(addr, cfg, None)
            if verdict == "KILLED":
                return 130
        log("WATCH", "watchlist complete")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
