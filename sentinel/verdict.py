"""Deterministic verdict rules. The verdict is computed here, in code,
from measured numbers only. An LLM (optional) may narrate the result;
it can never change it.
"""
from __future__ import annotations

SAFE = "SAFE"
CAUTION = "CAUTION"
DANGER = "DANGER"
INVALID = "INVALID"


def decide(findings: dict, cfg) -> tuple[str, list[str]]:
    """Return (verdict, reasons). Reasons name the rule that fired."""
    reasons: list[str] = []

    if findings.get("invalid_reason"):
        return INVALID, [f"INVALID: {findings['invalid_reason']}"]

    danger: list[str] = []
    caution: list[str] = []

    if findings.get("is_honeypot") is True:
        danger.append("honeypot confirmed by security API")
    if findings.get("sell_sim_ok") is False:
        danger.append("sell simulation reverted/failed (cannot sell)")
    buy_tax = findings.get("buy_tax_pct")
    sell_tax = findings.get("sell_tax_pct")
    if buy_tax is not None and buy_tax > cfg.tax_danger_pct:
        danger.append(f"buy tax {buy_tax:.1f}% > {cfg.tax_danger_pct:.0f}%")
    if sell_tax is not None and sell_tax > cfg.tax_danger_pct:
        danger.append(f"sell tax {sell_tax:.1f}% > {cfg.tax_danger_pct:.0f}%")
    if findings.get("pair") in (None, "", "0x" + "0" * 40):
        danger.append("no PancakeSwap pair against WBNB")
    liq = findings.get("liquidity_wbnb")
    if liq is not None and liq < cfg.liquidity_floor_wbnb:
        danger.append(
            f"real WBNB liquidity {liq:.4f} below floor "
            f"{cfg.liquidity_floor_wbnb:.2f}")

    if liq is not None and cfg.liquidity_floor_wbnb <= liq < cfg.liquidity_thin_wbnb:
        caution.append(f"thin liquidity ({liq:.4f} WBNB)")
    top = findings.get("top_holder_pct")
    if top is not None and top > cfg.holder_caution_pct:
        caution.append(f"top holder outside pool holds {top:.1f}%")
    if findings.get("verified") is False:
        caution.append("contract source not verified on Sourcify")
    if findings.get("is_mintable") is True:
        caution.append("supply is mintable")
    if findings.get("owner_renounced") is False:
        caution.append("ownership not renounced")
    age_h = findings.get("pair_age_hours")
    if age_h is not None and age_h < cfg.young_pair_hours:
        caution.append(f"pair is very young ({age_h:.2f} h)")
    if findings.get("security_api_missing"):
        caution.append("security API has not indexed this token yet")
    if findings.get("hidden_owner") is True:
        caution.append("hidden owner reported")
    if findings.get("can_take_back_ownership") is True:
        caution.append("owner can take back ownership")
    if findings.get("is_open_source") is False:
        caution.append("contract not open source (GoPlus)")

    if danger:
        return DANGER, danger + caution
    if caution:
        return CAUTION, caution
    return SAFE, ["all checks passed with measured numbers"]
