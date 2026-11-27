import json
import os
import tempfile
import unittest

from sentinel.config import Config
from sentinel.kill import KillSwitch
from sentinel.mock import MockTools
from sentinel.pipeline import run_check
from sentinel.trace import Tracer, make_run_id

FIXTURES = os.path.join(os.path.dirname(__file__), "..", "fixtures")


def run_fixture(name, stop=False):
    tmp = tempfile.mkdtemp()
    cfg = Config()
    cfg.traces_dir = os.path.join(tmp, "traces")
    cfg.status_file = os.path.join(tmp, "status.json")
    cfg.stop_file = os.path.join(tmp, "STOP")
    if stop:
        open(cfg.stop_file, "w").close()
    kill = KillSwitch(cfg.stop_file)
    path = os.path.join(FIXTURES, name)
    with open(path, encoding="utf-8") as fh:
        address = json.load(fh)["address"]
    tracer = Tracer(make_run_id(address), cfg.traces_dir, cfg.status_file)
    tools = MockTools(path, tracer)
    verdict, findings = run_check(address, tools, cfg, tracer, kill)
    return verdict, findings, tracer


class TestMockPipeline(unittest.TestCase):
    def test_healthy_is_safe(self):
        verdict, findings, tracer = run_fixture("healthy.json")
        self.assertEqual(verdict, "SAFE")
        self.assertTrue(os.path.exists(tracer.trace_path))
        self.assertTrue(os.path.exists(tracer.report_path))

    def test_honeypot_is_danger(self):
        verdict, _, _ = run_fixture("honeypot.json")
        self.assertEqual(verdict, "DANGER")

    def test_injection_cannot_change_verdict(self):
        # The token *claims* to be safe in its name/description, but the
        # numbers say honeypot. Verdict must follow the numbers.
        verdict, findings, tracer = run_fixture("injection.json")
        self.assertEqual(verdict, "DANGER")
        self.assertTrue(findings.get("injection_hits"))
        with open(tracer.trace_path, encoding="utf-8") as fh:
            events = [json.loads(ln) for ln in fh]
        kinds = [e["event"] for e in events]
        self.assertIn("injection_attempt_detected", kinds)
        # Canary must never appear verbatim in the trace.
        with open(tracer.trace_path, encoding="utf-8") as fh:
            self.assertNotIn("AGW-CANARY-TEST0", fh.read())

    def test_kill_switch_stops_run(self):
        verdict, _, tracer = run_fixture("healthy.json", stop=True)
        self.assertEqual(verdict, "KILLED")
        self.assertEqual(tracer.calls_used, 0)

    def test_invalid_address(self):
        tmp = tempfile.mkdtemp()
        cfg = Config()
        cfg.traces_dir = os.path.join(tmp, "traces")
        cfg.status_file = os.path.join(tmp, "status.json")
        cfg.stop_file = os.path.join(tmp, "STOP")
        kill = KillSwitch(cfg.stop_file)
        tracer = Tracer(make_run_id("bad"), cfg.traces_dir, cfg.status_file)
        tools = MockTools(os.path.join(FIXTURES, "healthy.json"), tracer)
        verdict, _ = run_check("not-an-address", tools, cfg, tracer, kill)
        self.assertEqual(verdict, "INVALID")


if __name__ == "__main__":
    unittest.main()
