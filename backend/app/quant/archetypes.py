from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class UtilityArchetype:
    id: str
    code: str
    short: str
    name: str
    business_model: str
    jurisdiction: str
    rating: str
    eq_pct: float  # Regulatory equity layer (%)
    allowed_roe: float  # %
    reg_lag: float  # % drag on earned ROE
    debt_spread_bps: float  # embedded debt spread vs 10Y UST
    rb0_b: float  # Starting Rate Base or EV ($B)
    capex_pct_rb: float  # Annual CapEx as % of Rate Base
    depr_pct_rb: float  # Annual Depreciation as % of Rate Base
    div_yield: float  # %
    payout_pct: float  # %
    ffo_trigger: float  # Moody's/S&P FFO/Debt downgrade threshold (%)
    erp_pct: float  # Equity risk premium over 10Y UST
    desk_thesis: str


BASE_UST_10Y: float = 4.99
BASE_BBB_OAS: float = 1.15  # 115 bps

ARCHETYPES: List[UtilityArchetype] = [
    UtilityArchetype(
        id="SE_IOU",
        code="SE_IOU",
        short="Southeast IOU",
        name="Southeast Vertically Integrated IOU",
        business_model="Regulated Vertically Integrated",
        jurisdiction="Constructive Formula Rate Plan",
        rating="Baa1",
        eq_pct=52.0,
        allowed_roe=10.1,
        reg_lag=0.30,
        debt_spread_bps=-14.0,
        rb0_b=42.0,
        capex_pct_rb=11.2,
        depr_pct_rb=4.4,
        div_yield=3.8,
        payout_pct=64.0,
        ffo_trigger=15.0,
        erp_pct=3.6,
        desk_thesis=(
            "Top-tier regulatory construct with annual formula rate updates and minimal lag; "
            "supports steady 6.8% rate-base compounding while preserving a comfortable FFO/Debt "
            "cushion above Baa1 downgrade triggers."
        ),
    ),
    UtilityArchetype(
        id="TX_TND",
        code="TX_TND",
        short="Texas T&D",
        name="Texas ERCOT T&D Wires Utility",
        business_model="Regulated T&D Wires",
        jurisdiction="PUCT DCRF / TCOS Riders",
        rating="Baa1",
        eq_pct=45.0,
        allowed_roe=9.7,
        reg_lag=0.40,
        debt_spread_bps=6.0,
        rb0_b=28.0,
        capex_pct_rb=13.0,
        depr_pct_rb=4.6,
        div_yield=3.4,
        payout_pct=60.0,
        ffo_trigger=14.0,
        erp_pct=3.6,
        desk_thesis=(
            "Pure-play transmission and distribution utility benefiting from ERCOT load growth "
            "and semi-annual capital recovery riders, offset by a thinner 45% regulatory equity "
            "layer that elevates debt funding needs."
        ),
    ),
    UtilityArchetype(
        id="MW_REG",
        code="MW_REG",
        short="Midwest Dual",
        name="Midwest Regulated Electric & Gas",
        business_model="Regulated Dual-Fuel IOU",
        jurisdiction="Forward Test Year",
        rating="Baa2",
        eq_pct=50.0,
        allowed_roe=9.5,
        reg_lag=0.50,
        debt_spread_bps=-4.0,
        rb0_b=31.0,
        capex_pct_rb=10.4,
        depr_pct_rb=4.2,
        div_yield=4.1,
        payout_pct=66.0,
        ffo_trigger=14.0,
        erp_pct=3.6,
        desk_thesis=(
            "Balanced coal-to-renewables transition profile with predictable forward test-year recovery; "
            "moderate CapEx intensity keeps FFO/Debt stable despite lower headline allowed ROE."
        ),
    ),
    UtilityArchetype(
        id="CA_IOU",
        code="CA_IOU",
        short="Calif. IOU",
        name="California Wildfire-Exposed IOU",
        business_model="Regulated West Coast IOU",
        jurisdiction="CPUC / AB 1054 Wildfire Fund",
        rating="Baa2",
        eq_pct=52.0,
        allowed_roe=10.3,
        reg_lag=0.60,
        debt_spread_bps=66.0,
        rb0_b=54.0,
        capex_pct_rb=12.2,
        depr_pct_rb=4.7,
        div_yield=3.2,
        payout_pct=55.0,
        ffo_trigger=15.0,
        erp_pct=3.9,
        desk_thesis=(
            "Higher allowed ROE compensates for inverse condemnation wildfire liability and elevated "
            "borrowing spreads; undergrounding CapEx drives rapid rate-base growth but requires "
            "disciplined equity issuance."
        ),
    ),
    UtilityArchetype(
        id="DIV_HYB",
        code="DIV_HYB",
        short="Reg + Renew.",
        name="Diversified Regulated + Renewables",
        business_model="75% Regulated / 25% Contracted",
        jurisdiction="75% Regulated / 25% PPA Fleet",
        rating="Baa1",
        eq_pct=48.0,
        allowed_roe=9.9,
        reg_lag=0.40,
        debt_spread_bps=16.0,
        rb0_b=62.0,
        capex_pct_rb=12.6,
        depr_pct_rb=4.7,
        div_yield=3.5,
        payout_pct=62.0,
        ffo_trigger=16.0,
        erp_pct=3.7,
        desk_thesis=(
            "Combines a large regulated utility anchor with contracted wind, solar, and storage development; "
            "tax-credit monetization supports FFO but carries higher business-risk downgrade thresholds (16%)."
        ),
    ),
    UtilityArchetype(
        id="IPP_MER",
        code="IPP_MER",
        short="Merchant IPP",
        name="Merchant IPP (Nuclear & CCGT)",
        business_model="Unregulated Merchant IPP",
        jurisdiction="Unregulated ERCOT / PJM Fleet",
        rating="Ba1 / BBB-",
        eq_pct=38.0,
        allowed_roe=13.8,
        reg_lag=0.0,
        debt_spread_bps=111.0,
        rb0_b=24.0,
        capex_pct_rb=5.5,
        depr_pct_rb=4.5,
        div_yield=2.1,
        payout_pct=32.0,
        ffo_trigger=22.0,
        erp_pct=5.2,
        desk_thesis=(
            "Unregulated generator capturing power spark-spread expansion and nuclear PTC floors; "
            "requires much higher FFO/Debt (>22%) to sustain investment-grade crossover status "
            "given commodity cash-flow volatility."
        ),
    ),
]

ARCHETYPE_MAP: Dict[str, UtilityArchetype] = {a.id: a for a in ARCHETYPES}
ARCHETYPE_IDS: List[str] = [a.id for a in ARCHETYPES]
