from __future__ import annotations

import hmac
from typing import Any, Dict

from openai import OpenAI

from app.config import settings


def verify_access_code(submitted: str) -> bool:
    expected = settings.brief_access_code.strip()
    if not expected:
        return True
    return hmac.compare_digest(submitted.strip(), expected)


def _deterministic_brief(arch: Dict[str, Any], reg: Dict[str, Any]) -> str:
    return (
        f"Regulatory & Return Posture ({arch['name']}, {reg['regime'].title()} Regime): "
        f"Under a {arch['jurisdiction']} construct ({reg['eq_pct']:.0f}% equity / {reg['debt_pct']:.0f}% debt), "
        f"earned ROE clears at {reg['earned_roe']:.1f}% against an allowed ROE of {reg['allowed_roe']:.1f}% "
        f"(+{reg['roe_spread_ust']:.1f}% over 10Y Treasury), driving a {reg['rate_base_cagr']:.1f}% 5-year rate-base CAGR.\n\n"
        f"Credit Cushion & Coverage: Year-1 FFO/Debt stands at {reg['y1_ffo_debt']:.1f}% against the "
        f"{arch['ffo_trigger']:.1f}% downgrade trigger ({reg['y1_cushion_bps']:+d} bps cushion), with "
        f"{reg['y1_dscr']:.2f}x DSCR and {reg['y1_int_cov']:.1f}x EBITDA interest coverage at a "
        f"{reg['cost_of_debt']:.2f}% embedded cost of debt.\n\n"
        f"Valuation & Capital Discipline: Fair value implies {reg['p_rb_multiple']:.2f}x Rate Base "
        f"({reg['pe_multiple']:.1f}x forward P/E) and {reg['tsr_pct']:.1f}% total shareholder return. "
        f"Credit desks should monitor CapEx funding mix and equity issuance discipline under higher interest rates."
    )


def generate_utility_brief(arch: Dict[str, Any], reg: Dict[str, Any]) -> Dict[str, Any]:
    if not settings.openai_api_key:
        return {"source": "deterministic", "brief": _deterministic_brief(arch, reg)}

    prompt = (
        "You are a senior utility credit and equity valuation analyst. Write a crisp 3-paragraph "
        "institutional brief (no markdown headings, no em-dashes, under 170 words) covering: "
        "(1) allowed vs. earned ROE and rate-base CAGR, (2) FFO/Debt cushion vs. Moody's/S&P downgrade trigger "
        "and DSCR/interest coverage, and (3) fair P/Rate Base, P/E, and financing discipline.\n\n"
        f"Archetype: {arch['name']} ({arch['code']}, {arch['rating']})\n"
        f"Jurisdiction: {arch['jurisdiction']}\n"
        f"Regime: {reg['regime']}\n"
        f"Capital Structure: {reg['eq_pct']}% Equity / {reg['debt_pct']}% Debt | Cost of Debt: {reg['cost_of_debt']}%\n"
        f"Allowed ROE: {reg['allowed_roe']}% | Earned ROE: {reg['earned_roe']}% | WACC: {reg['wacc']}%\n"
        f"5Y Rate Base CAGR: {reg['rate_base_cagr']}%\n"
        f"Y1 FFO/Debt: {reg['y1_ffo_debt']}% vs Trigger {arch['ffo_trigger']}% ({reg['y1_cushion_bps']:+d} bps)\n"
        f"Y1 DSCR: {reg['y1_dscr']}x | EBITDA/Interest: {reg['y1_int_cov']}x\n"
        f"Valuation: {reg['p_rb_multiple']}x Rate Base | {reg['pe_multiple']}x P/E | TSR: {reg['tsr_pct']}%"
    )

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        resp = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": "Concise institutional utility credit analyst. Avoid long dashes."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.25,
            max_tokens=320,
        )
        text = (resp.choices[0].message.content or "").strip()
        if text:
            return {"source": "live", "brief": text}
    except Exception:
        pass

    return {"source": "deterministic", "brief": _deterministic_brief(arch, reg)}
