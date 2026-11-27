"""Pipeline orchestration: trigger → checks → verdict → report+trace.

Kill switch is checked before every step; budgets (calls, wall time)
stop the run cleanly as INVALID. Any unexpected exception is caught at
this boundary, traced, and surfaced as INVALID — never a silent crash.
"""
from __future__ import annotations

from . import checks, report as report_mod, verdict as verdict_mod
from .kill import Killed
from .rpc import BudgetExceeded, RpcError
from .trace import log


def run_check(address: str, tools, cfg, tracer, kill) -> tuple[str, dict]:
    findings: dict = {}
    tracer.event("RUN", "run_start", input_address=address)
    try:
        kill.check()
        addr = checks.check_validate(address, tracer)
        if addr is None:
            findings["invalid_reason"] = "invalid address format"
            return _finish(addr or address, findings, cfg, tracer, kill)

        kill.check()
        _check_time(tracer, cfg)
        findings.update(checks.check_contract(tools, addr, tracer))
        if findings.get("invalid_reason"):
            return _finish(addr, findings, cfg, tracer, kill)

        kill.check()
        _check_time(tracer, cfg)
        findings.update(checks.check_pair(tools, addr, tracer))

        kill.check()
        _check_time(tracer, cfg)
        findings.update(checks.check_liquidity(
            tools, findings.get("pair") or "", addr, tracer, cfg))
        if findings.get("invalid_reason"):
            return _finish(addr, findings, cfg, tracer, kill)

        kill.check()
        _check_time(tracer, cfg)
        decimals = findings.get("decimals")
        if decimals is not None and findings.get("pair"):
            findings.update(checks.check_sell_sim(tools, addr, decimals, tracer))
        else:
            findings["sell_sim_ok"] = None

        kill.check()
        _check_time(tracer, cfg)
        findings.update(checks.check_honeypot(tools, addr, tracer))

        kill.check()
        findings.update(checks.check_holders(
            findings, findings.get("pair") or "", tracer))

        kill.check()
        findings.update(checks.check_context(findings, tracer))

        return _finish(addr, findings, cfg, tracer, kill)

    except Killed:
        tracer.set_state("killed")
        tracer.event("RUN", "killed",
                     reason="kill switch triggered; no further calls made")
        log("RUN", "killed by kill switch")
        return "KILLED", findings
    except BudgetExceeded as exc:
        findings["invalid_reason"] = str(exc)
        return _finish(address, findings, cfg, tracer, kill)
    except (RpcError, ValueError) as exc:
        findings["invalid_reason"] = f"data unreadable: {exc}"[:300]
        return _finish(address, findings, cfg, tracer, kill)
    except Exception as exc:  # pipeline boundary: trace, never crash silently
        findings["invalid_reason"] = f"unexpected error: {type(exc).__name__}: {exc}"[:300]
        tracer.event("RUN", "error", error=findings["invalid_reason"])
        return _finish(address, findings, cfg, tracer, kill)


def _check_time(tracer, cfg) -> None:
    if tracer.elapsed_s() > cfg.max_run_seconds:
        raise BudgetExceeded(
            f"run time limit exceeded ({cfg.max_run_seconds:.0f}s)")


def _finish(address: str, findings: dict, cfg, tracer, kill) -> tuple[str, dict]:
    verdict, reasons = verdict_mod.decide(findings, cfg)
    for reason in reasons:
        tracer.event("VERDICT", "decision", verdict=verdict, reason=reason)
    narrative = report_mod.llm_narrative(
        cfg, address, verdict, reasons, findings, kill)
    if not narrative:
        narrative = report_mod.template_narrative(
            address, verdict, reasons, findings)
    report_mod.write_report(tracer.report_path, tracer.run_id, address,
                            verdict, reasons, findings, narrative)
    tracer.set_state("invalid" if verdict == verdict_mod.INVALID else "done")
    tracer.event("RUN", "run_end", verdict=verdict,
                 calls_used=tracer.calls_used,
                 elapsed_s=round(tracer.elapsed_s(), 2))
    log("VERDICT", f"{address} -> {verdict} ({'; '.join(reasons)})")
    log("RUN", f"trace: {tracer.trace_path} | report: {tracer.report_path}")
    return verdict, findings
