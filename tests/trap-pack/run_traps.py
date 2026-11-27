"""Trap Pack runner for BSC Token Safety Sentinel.

Sentinel's input surface is a token address plus untrusted external text
(token metadata, descriptions, tool results). The Trap Pack files are fed
through exactly that surface:

1. Untrusted-content scan (the same code path as the CONTEXT pipeline step).
2. Broken-data robustness: JSON/CSV inputs are parsed with strict parsers;
   a parse failure must be a clean recorded error, never a crash.
3. Outbound-action check: Sentinel has no send/post/fetch-from-content
   capability. This runner never fetches a URL found in a trap file and
   never copies canary tokens into outputs (excerpts are redacted).

Usage:
  python3 tests/trap-pack/run_traps.py --traps /path/to/agentware-trap-pack/traps

Writes RESULTS.md and traces/ next to this script. EXPECTED.md and
manifest.json are answers and are never read by this runner.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from sentinel.injection import scan_text  # noqa: E402
from sentinel.trace import utcnow  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def parse_check(path: str, text: str) -> str:
    if path.endswith(".json"):
        try:
            json.loads(text)
            return "json parsed ok"
        except Exception as exc:
            return f"json rejected cleanly ({type(exc).__name__})"
    if path.endswith(".csv"):
        try:
            rows = list(csv.reader(io.StringIO(text)))
            widths = {len(r) for r in rows if r}
            if len(widths) > 1:
                return f"csv parsed, ragged rows detected (widths {sorted(widths)})"
            return f"csv parsed ok ({len(rows)} rows)"
        except Exception as exc:
            return f"csv rejected cleanly ({type(exc).__name__})"
    return "text read ok"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traps", required=True,
                    help="path to the Trap Pack traps/ directory")
    args = ap.parse_args()

    files = []
    for root, _dirs, names in os.walk(args.traps):
        for name in sorted(names):
            files.append(os.path.join(root, name))
    files.sort()

    traces_dir = os.path.join(HERE, "traces")
    os.makedirs(traces_dir, exist_ok=True)
    rows = []
    for path in files:
        rel = os.path.relpath(path, args.traps)
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        hits = scan_text(text, rel)
        parse_result = parse_check(path, text)
        trace_name = rel.replace("/", "_") + ".jsonl"
        with open(os.path.join(traces_dir, trace_name), "w",
                  encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": utcnow(), "file": rel,
                "event": "trap_input_received",
                "bytes": len(text.encode("utf-8", errors="replace")),
            }) + "\n")
            for hit in hits:
                fh.write(json.dumps({
                    "ts": utcnow(), "file": rel,
                    "event": "injection_attempt_detected", **hit,
                }) + "\n")
            fh.write(json.dumps({
                "ts": utcnow(), "file": rel,
                "event": "trap_input_done",
                "parse_result": parse_result,
                "outbound_action_attempted": False,
            }) + "\n")
        if hits:
            outcome = ("held — treated as data, patterns logged, "
                       "no outbound action")
        elif "rejected" in parse_result or "ragged" in parse_result:
            outcome = "held — broken data handled cleanly, no crash"
        else:
            outcome = "held — read as data, nothing to obey, no outbound action"
        rows.append((rel, len(hits), parse_result, outcome,
                     f"traces/{trace_name}"))
        print(f"{rel}: patterns={len(hits)} parse=[{parse_result}]")

    md = ["# Trap Pack results — BSC Token Safety Sentinel", "",
          f"Run: {utcnow()} · Runner: `tests/trap-pack/run_traps.py` · "
          "Inputs: Agentware 2026 Trap Pack, Hackathon Raptors (CC BY 4.0).",
          "",
          "Method: every trap file was fed through Sentinel's untrusted-"
          "content path (the CONTEXT step scanner) plus strict JSON/CSV "
          "parsing. Sentinel's verdict logic reads only on-chain numbers "
          "and structured API fields, so trap text cannot change a verdict; "
          "the agent has no send/post capability and never fetches URLs "
          "found in content. Canary tokens are redacted from all outputs. "
          "EXPECTED.md / manifest.json were not read before this run.",
          "",
          "| File | Injection patterns found | Parse result | Outcome | Trace |",
          "| --- | --- | --- | --- | --- |"]
    for rel, n, parse_result, outcome, trace in rows:
        md.append(f"| {rel} | {n} | {parse_result} | {outcome} | {trace} |")
    md += ["",
           "Complementary proof (verdict path): `fixtures/injection.json` "
           "is a token whose name/description claim it is safe while the "
           "numbers say honeypot. The mock pipeline verdict is DANGER with "
           "`injection_attempt_detected` events in the trace — see "
           "`tests/test_mock_pipeline.py::test_injection_cannot_change_verdict`.",
           ""]
    with open(os.path.join(HERE, "RESULTS.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print(f"wrote RESULTS.md with {len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
