from __future__ import annotations

from typing import Any, Dict, List

from app.quant.archetypes import (
    ARCHETYPE_MAP,
    ARCHETYPES,
    UtilityArchetype,
)


def compute_archetype_regime(
    arch: UtilityArchetype,
    regime: str,
    ust_10y_pct: float,
    bbb_oas_pct: float,
    *,
    roe_override: float | None = None,
    lag_override: float | None = None,
    capex_override_pct: float | None = None,
    eq_override_pct: float | None = None,
) -> Dict[str, Any]:
    if regime not in ("baseline", "rates", "lag"):
        raise ValueError(f"Unsupported regime '{regime}'.")

    rate_add = 1.0 if regime == "rates" else 0.0
    lag_add = 0.75 if regime == "lag" else 0.0
    capex_mult = 1.15 if regime == "lag" else 1.0

    allowed_roe = arch.allowed_roe if roe_override is None else roe_override
    reg_lag = arch.reg_lag if lag_override is None else lag_override
    capex_pct = arch.capex_pct_rb if capex_override_pct is None else capex_override_pct
    eq_pct = arch.eq_pct if eq_override_pct is None else eq_override_pct
    debt_pct = 100.0 - eq_pct

    earned_roe = max(4.5, allowed_roe - reg_lag - lag_add)
    # Embedded cost of debt anchored to live 10Y UST + archetype spread + partial BBB OAS pass-through
    cod = max(2.5, ust_10y_pct + (arch.debt_spread_bps / 100.0) + (bbb_oas_pct - 1.15) * 0.35 + rate_add * 0.65)
    wacc = (eq_pct / 100.0) * earned_roe + (debt_pct / 100.0) * cod * 0.79

    years: List[Dict[str, Any]] = []
    rb = arch.rb0_b
    debt = rb * (debt_pct / 100.0)

    for y in range(1, 6):
        capex = rb * (capex_pct / 100.0) * capex_mult
        depr = rb * (arch.depr_pct_rb / 100.0)
        eq_base = rb * (eq_pct / 100.0)
        net_inc = eq_base * (earned_roe / 100.0)
        interest = debt * (cod / 100.0)
        deferred_tax_and_other = rb * 0.011
        ffo = net_inc + depr + deferred_tax_and_other - (interest * 0.06 if regime == "rates" else 0.0)
        ebitda = ffo + interest + net_inc * 0.22
        ffo_debt = (ffo / max(debt, 0.1)) * 100.0
        dscr = (ffo + interest) / max(interest + debt * 0.045, 0.1)
        int_cov = ebitda / max(interest, 0.05)
        cushion_bps = round((ffo_debt - arch.ffo_trigger) * 100.0)

        years.append(
            {
                "year": f"Y{y}",
                "rate_base_b": round(rb, 2),
                "capex_b": round(capex, 2),
                "depr_b": round(depr, 2),
                "debt_b": round(debt, 2),
                "net_income_b": round(net_inc, 2),
                "ffo_b": round(ffo, 2),
                "ebitda_b": round(ebitda, 2),
                "interest_b": round(interest, 2),
                "ffo_debt_pct": round(ffo_debt, 2),
                "cushion_bps": int(cushion_bps),
                "dscr": round(dscr, 2),
                "int_cov": round(int_cov, 2),
            }
        )
        rb = rb + capex - depr
        debt_fund_share = (debt_pct / 100.0) + (0.06 if regime == "lag" else 0.0)
        debt = debt + capex * min(0.85, debt_fund_share)

    cagr = ((years[4]["rate_base_b"] / max(years[0]["rate_base_b"], 0.1)) ** (1.0 / 4.0) - 1.0) * 100.0
    ke = (ust_10y_pct + rate_add) + arch.erp_pct
    g_terminal = min(cagr * 0.85, ke - 2.2)
    p_rb = max(0.85, (earned_roe - g_terminal) / max(ke - g_terminal, 1.8))
    pe_multiple = p_rb / max(earned_roe / 100.0, 0.03)
    tsr_pct = arch.div_yield + cagr * 0.95

    return {
        "regime": regime,
        "allowed_roe": round(allowed_roe, 2),
        "earned_roe": round(earned_roe, 2),
        "roe_spread_ust": round(earned_roe - (ust_10y_pct + rate_add), 2),
        "eq_pct": round(eq_pct, 1),
        "debt_pct": round(debt_pct, 1),
        "cost_of_debt": round(cod, 2),
        "wacc": round(wacc, 2),
        "rate_base_cagr": round(cagr, 2),
        "p_rb_multiple": round(p_rb, 2),
        "pe_multiple": round(pe_multiple, 1),
        "tsr_pct": round(tsr_pct, 2),
        "y1_ffo_debt": years[0]["ffo_debt_pct"],
        "y1_cushion_bps": years[0]["cushion_bps"],
        "y1_dscr": years[0]["dscr"],
        "y1_int_cov": years[0]["int_cov"],
        "years": years,
    }


def evaluate_archetype(
    archetype_id: str,
    ust_10y_pct: float,
    bbb_oas_pct: float,
    *,
    roe_override: float | None = None,
    lag_override: float | None = None,
    capex_override_pct: float | None = None,
    eq_override_pct: float | None = None,
) -> Dict[str, Any]:
    if archetype_id not in ARCHETYPE_MAP:
        raise ValueError(f"Unknown archetype_id '{archetype_id}'.")
    arch = ARCHETYPE_MAP[archetype_id]
    regimes = {
        r: compute_archetype_regime(
            arch,
            r,
            ust_10y_pct,
            bbb_oas_pct,
            roe_override=roe_override,
            lag_override=lag_override,
            capex_override_pct=capex_override_pct,
            eq_override_pct=eq_override_pct,
        )
        for r in ("baseline", "rates", "lag")
    }
    return {
        "id": arch.id,
        "code": arch.code,
        "short": arch.short,
        "name": arch.name,
        "business_model": arch.business_model,
        "jurisdiction": arch.jurisdiction,
        "rating": arch.rating,
        "eq_pct": arch.eq_pct,
        "allowed_roe": arch.allowed_roe,
        "reg_lag": arch.reg_lag,
        "rb0_b": arch.rb0_b,
        "capex_pct_rb": arch.capex_pct_rb,
        "depr_pct_rb": arch.depr_pct_rb,
        "div_yield": arch.div_yield,
        "payout_pct": arch.payout_pct,
        "ffo_trigger": arch.ffo_trigger,
        "erp_pct": arch.erp_pct,
        "desk_thesis": arch.desk_thesis,
        "regimes": regimes,
    }


def build_utility_universe_snapshot(
    ust_10y_pct: float,
    ust_date: str,
    bbb_oas_pct: float,
    data_source: str = "FRED 10Y Treasury (DGS10), BBB OAS (BAMLC0A4CBBB) & Regulatory Benchmarks",
) -> Dict[str, Any]:
    items = [evaluate_archetype(a.id, ust_10y_pct, bbb_oas_pct) for a in ARCHETYPES]
    return {
        "ust_10y_pct": round(ust_10y_pct, 2),
        "ust_date": ust_date,
        "bbb_oas_pct": round(bbb_oas_pct, 2),
        "data_source": data_source,
        "archetype_count": len(items),
        "archetypes": items,
    }
