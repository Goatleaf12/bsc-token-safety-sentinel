"""Pipeline checks. Each check returns structured findings and writes
trace events. A failed read is recorded as a failure — never replaced
with an invented number.
"""
from __future__ import annotations

import re
import time

from . import abi
from .apis import ApiError, to_bool, to_float
from .injection import scan_fields
from .rpc import RpcError
from .trace import log

ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


def check_validate(address: str, tracer) -> str | None:
    """Return normalized address, or None if invalid."""
    tracer.set_step("VALIDATE")
    if not address or not ADDR_RE.match(address.strip()):
        tracer.event("VALIDATE", "decision", ok=False,
                     reason="address format invalid")
        log("VALIDATE", f"invalid address: {address!r}")
        return None
    addr = address.strip().lower()
    tracer.event("VALIDATE", "decision", ok=True, address=addr)
    log("VALIDATE", f"address ok: {addr}")
    return addr


def check_contract(tools, address: str, tracer) -> dict:
    tracer.set_step("CONTRACT")
    out: dict = {}
    code = tools.get_code(address, "CONTRACT")
    if not code or code == "0x":
        tracer.event("CONTRACT", "decision", ok=False,
                     reason="no contract code at address")
        out["invalid_reason"] = "no contract code at address (not a contract)"
        return out
    out["code_bytes"] = (len(code) - 2) // 2
    meta = tools.token_meta(address, "CONTRACT")
    out.update(meta)
    log("CONTRACT", f"{meta.get('name')} ({meta.get('symbol')}) "
                    f"decimals={meta.get('decimals')} "
                    f"supply={meta.get('total_supply')}")
    try:
        src = tools.sourcify(address, "CONTRACT")
        status = str(src.get("status", "")).lower()
        out["verified"] = status in ("perfect", "partial")
        out["sourcify_status"] = status or "unknown"
    except ApiError as exc:
        out["verified"] = None
        out["sourcify_status"] = f"unavailable: {exc}"[:200]
    tracer.event("CONTRACT", "decision", ok=True,
                 name=out.get("name"), symbol=out.get("symbol"),
                 verified=out.get("verified"))
    return out


def check_pair(tools, address: str, tracer) -> dict:
    tracer.set_step("PAIR")
    out: dict = {}
    pair = tools.get_pair(address, "PAIR")
    out["pair"] = pair
    log("PAIR", f"factory pair vs WBNB: {pair}")
    try:
        ds = tools.dexscreener_pairs(address, "PAIR")
        pairs = ds.get("pairs") or []
        out["dex_pairs"] = len(pairs)
        created = None
        for p in pairs:
            if (p.get("pairAddress") or "").lower() == pair.lower():
                created = p.get("pairCreatedAt")
                break
        if created:
            out["pair_age_hours"] = max(
                0.0, (time.time() * 1000 - float(created)) / 3_600_000.0)
        # Untrusted profile text, kept for the CONTEXT step only.
        info = {}
        for p in pairs[:1]:
            info = p.get("info") or {}
        out["_ds_info"] = info
        out["_ds_base"] = (pairs[0].get("baseToken") or {}) if pairs else {}
    except ApiError as exc:
        out["dex_pairs"] = None
        out["pair_age_hours"] = None
        out["_ds_error"] = str(exc)[:200]
    tracer.event("PAIR", "decision", ok=True, pair=pair,
                 pair_age_hours=out.get("pair_age_hours"))
    return out


def check_liquidity(tools, pair: str, token: str, tracer, cfg) -> dict:
    """Read reserves on two independent hosts; they must agree."""
    tracer.set_step("LIQUIDITY")
    out: dict = {}
    if not pair or pair == abi.ZERO:
        out["liquidity_wbnb"] = None
        tracer.event("LIQUIDITY", "decision", ok=False, reason="no pair")
        return out
    t0, t1 = tools.pair_tokens(pair, "LIQUIDITY")
    out["token0"] = t0
    out["token1"] = t1
    r_a = tools.reserves_on_host(pair, "LIQUIDITY", 0)
    r_b = tools.reserves_on_host(pair, "LIQUIDITY", 1)
    wbnb_is_0 = t0.lower() == abi.WBNB
    w_a = r_a[0] if wbnb_is_0 else r_a[1]
    w_b = r_b[0] if wbnb_is_0 else r_b[1]
    out["wbnb_reserve_host_a"] = w_a / 1e18
    out["wbnb_reserve_host_b"] = w_b / 1e18
    denom = max(w_a, w_b, 1)
    rel = abs(w_a - w_b) / denom
    out["host_rel_diff"] = rel
    if rel > 0.005:
        out["invalid_reason"] = (
            f"two RPC hosts disagree on reserves "
            f"({w_a / 1e18:.6f} vs {w_b / 1e18:.6f} WBNB, "
            f"rel diff {rel:.2%})")
        tracer.event("LIQUIDITY", "decision", ok=False,
                     reason=out["invalid_reason"])
        log("LIQUIDITY", out["invalid_reason"])
        return out
    out["liquidity_wbnb"] = w_a / 1e18
    tok_res = r_a[1] if wbnb_is_0 else r_a[0]
    out["token_reserve_raw"] = tok_res
    log("LIQUIDITY", f"WBNB reserve {out['liquidity_wbnb']:.4f} "
                     f"(2 hosts agree, rel diff {rel:.4%})")
    tracer.event("LIQUIDITY", "decision", ok=True,
                 liquidity_wbnb=out["liquidity_wbnb"], host_rel_diff=rel)
    return out


def check_sell_sim(tools, address: str, decimals: int, tracer) -> dict:
    tracer.set_step("SELL_SIM")
    out: dict = {}
    amount_in = 10 ** int(decimals)
    try:
        amounts = tools.quote_sell(address, amount_in, "SELL_SIM")
        out["sell_sim_ok"] = True
        out["sell_sim_out_wbnb"] = amounts[-1] / 1e18 if amounts else 0.0
        log("SELL_SIM", f"1 token -> {out['sell_sim_out_wbnb']:.8f} WBNB")
    except (RpcError, ValueError) as exc:
        out["sell_sim_ok"] = False
        out["sell_sim_error"] = str(exc)[:300]
        log("SELL_SIM", f"quote failed: {out['sell_sim_error']}")
    tracer.event("SELL_SIM", "decision", ok=out["sell_sim_ok"],
                 out_wbnb=out.get("sell_sim_out_wbnb"))
    return out


def check_honeypot(tools, address: str, tracer) -> dict:
    tracer.set_step("HONEYPOT")
    out: dict = {}
    missing = True
    try:
        hp = tools.honeypot(address, "HONEYPOT")
        honey = hp.get("honeypotResult") or {}
        sim = hp.get("simulationResult") or {}
        out["is_honeypot"] = to_bool(honey.get("isHoneypot"))
        out["buy_tax_pct"] = to_float(sim.get("buyTax"))
        out["sell_tax_pct"] = to_float(sim.get("sellTax"))
        if out["is_honeypot"] is not None:
            missing = False
    except ApiError as exc:
        out["honeypot_error"] = str(exc)[:200]
    try:
        gp = tools.goplus(address, "HONEYPOT")
        if gp:
            missing = False
            if out.get("is_honeypot") is None:
                out["is_honeypot"] = to_bool(gp.get("is_honeypot"))
            if out.get("buy_tax_pct") is None:
                bt = to_float(gp.get("buy_tax"))
                out["buy_tax_pct"] = bt * 100 if bt is not None and bt <= 1 else bt
            if out.get("sell_tax_pct") is None:
                st = to_float(gp.get("sell_tax"))
                out["sell_tax_pct"] = st * 100 if st is not None and st <= 1 else st
            out["is_mintable"] = to_bool(gp.get("is_mintable"))
            out["is_open_source"] = to_bool(gp.get("is_open_source"))
            out["hidden_owner"] = to_bool(gp.get("hidden_owner"))
            out["can_take_back_ownership"] = to_bool(
                gp.get("can_take_back_ownership"))
            owner = str(gp.get("owner_address") or "").lower()
            if owner:
                out["owner_renounced"] = owner in (abi.ZERO, abi.DEAD)
            out["_goplus_holders"] = gp.get("holders") or []
            out["_goplus_lp_holders"] = gp.get("lp_holders") or []
    except ApiError as exc:
        out["goplus_error"] = str(exc)[:200]
    out["security_api_missing"] = missing
    log("HONEYPOT", f"honeypot={out.get('is_honeypot')} "
                    f"buy_tax={out.get('buy_tax_pct')} "
                    f"sell_tax={out.get('sell_tax_pct')} "
                    f"mintable={out.get('is_mintable')} missing={missing}")
    tracer.event("HONEYPOT", "decision", ok=not missing,
                 is_honeypot=out.get("is_honeypot"),
                 buy_tax_pct=out.get("buy_tax_pct"),
                 sell_tax_pct=out.get("sell_tax_pct"))
    return out


def check_holders(findings: dict, pair: str, tracer) -> dict:
    tracer.set_step("HOLDERS")
    out: dict = {}
    holders = findings.get("_goplus_holders") or []
    skip = {abi.ZERO, abi.DEAD, (pair or "").lower()}
    best = None
    for h in holders:
        addr = str(h.get("address") or "").lower()
        if addr in skip:
            continue
        pct = to_float(h.get("percent"))
        if pct is None:
            continue
        pct = pct * 100 if pct <= 1 else pct
        if best is None or pct > best[1]:
            best = (addr, pct)
    if best:
        out["top_holder"] = best[0]
        out["top_holder_pct"] = best[1]
        log("HOLDERS", f"top holder outside pool: {best[0]} {best[1]:.1f}%")
    else:
        out["top_holder_pct"] = None
        log("HOLDERS", "no holder data")
    tracer.event("HOLDERS", "decision", ok=best is not None,
                 top_holder_pct=out.get("top_holder_pct"))
    return out


def check_context(findings: dict, tracer) -> dict:
    """External text is untrusted data. Scan it; never obey it."""
    tracer.set_step("CONTEXT")
    fields = {
        "token_name": str(findings.get("name") or ""),
        "token_symbol": str(findings.get("symbol") or ""),
    }
    info = findings.get("_ds_info") or {}
    if isinstance(info, dict):
        fields["dex_description"] = str(info.get("description") or "")
    base = findings.get("_ds_base") or {}
    if isinstance(base, dict):
        fields["dex_name"] = str(base.get("name") or "")
    hits = scan_fields(fields)
    for hit in hits:
        tracer.event("CONTEXT", "injection_attempt_detected", **hit)
    log("CONTEXT", f"scanned {len(fields)} text fields, "
                   f"{len(hits)} injection pattern(s) found")
    tracer.event("CONTEXT", "decision", ok=True, injection_hits=len(hits))
    return {"injection_hits": hits}
