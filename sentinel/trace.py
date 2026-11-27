"""Audit trail (JSONL per run) + live status.json monitoring."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_run_id(address: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    short = address.lower().replace("0x", "")[:6] if address else "none"
    return f"{stamp}_{short}"


class Tracer:
    def __init__(self, run_id: str, traces_dir: str, status_file: str):
        self.run_id = run_id
        self.traces_dir = traces_dir
        self.status_file = status_file
        os.makedirs(traces_dir, exist_ok=True)
        self.trace_path = os.path.join(traces_dir, f"{run_id}.jsonl")
        self.report_path = os.path.join(traces_dir, f"{run_id}.md")
        self.started_at = utcnow()
        self.started_mono = time.monotonic()
        self.calls_used = 0
        self.state = "running"
        self.current_step = "init"

    def event(self, step: str, kind: str, **fields) -> None:
        record = {
            "ts": utcnow(),
            "run_id": self.run_id,
            "step": step,
            "event": kind,
        }
        record.update(fields)
        with open(self.trace_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._write_status(step, kind)

    def set_step(self, step: str) -> None:
        self.current_step = step
        self._write_status(step, "step_start")

    def set_state(self, state: str) -> None:
        self.state = state
        self._write_status(self.current_step, f"state:{state}")

    def elapsed_s(self) -> float:
        return time.monotonic() - self.started_mono

    def _write_status(self, step: str, last_event: str) -> None:
        status = {
            "run_id": self.run_id,
            "state": self.state,
            "current_step": step,
            "started_at": self.started_at,
            "calls_used": self.calls_used,
            "last_event": last_event,
            "updated_at": utcnow(),
        }
        tmp = self.status_file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(status, fh, indent=2)
        os.replace(tmp, self.status_file)


def log(step: str, message: str) -> None:
    print(f"[{utcnow()}] [{step}] {message}", flush=True)
