from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.quant.archetypes import ARCHETYPE_IDS, ARCHETYPE_MAP
from app.quant.utility_engine import build_utility_universe_snapshot, compute_archetype_regime


def test_six_utility_archetypes_complete():
    snap = build_utility_universe_snapshot(4.99, "2026-12-15", 1.15)
    assert snap["archetype_count"] == 6
    assert [a["id"] for a in snap["archetypes"]] == ARCHETYPE_IDS
    for arch in snap["archetypes"]:
        assert set(arch["regimes"].keys()) == {"baseline", "rates", "lag"}
        for reg in arch["regimes"].values():
            assert len(reg["years"]) == 5


def test_rate_shock_reduces_pe_and_raises_cost_of_debt():
    base = compute_archetype_regime(ARCHETYPE_MAP["SE_IOU"], "baseline", 4.99, 1.15)
    rates = compute_archetype_regime(ARCHETYPE_MAP["SE_IOU"], "rates", 4.99, 1.15)
    assert rates["cost_of_debt"] > base["cost_of_debt"]
    assert rates["pe_multiple"] < base["pe_multiple"]


def test_regulatory_lag_compresses_roe_and_ffo_cushion():
    base = compute_archetype_regime(ARCHETYPE_MAP["TX_TND"], "baseline", 4.99, 1.15)
    lag = compute_archetype_regime(ARCHETYPE_MAP["TX_TND"], "lag", 4.99, 1.15)
    assert lag["earned_roe"] < base["earned_roe"]
    assert lag["y1_ffo_debt"] < base["y1_ffo_debt"]


def test_merchant_ipp_has_higher_ffo_trigger_than_regulated_iou():
    assert ARCHETYPE_MAP["IPP_MER"].ffo_trigger > ARCHETYPE_MAP["SE_IOU"].ffo_trigger


def test_api_endpoints_and_stress():
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    r_uni = client.get("/api/universe")
    assert r_uni.status_code == 200
    assert r_uni.json()["archetype_count"] == 6

    r_stress = client.post(
        "/api/stress",
        json={
            "archetype_id": "CA_IOU",
            "regime": "rates",
            "ust_10y_pct": 5.25,
            "bbb_oas_pct": 1.40,
            "roe_override": 10.5,
            "eq_override_pct": 54.0,
        },
    )
    assert r_stress.status_code == 200
    assert r_stress.json()["archetype"]["id"] == "CA_IOU"


def test_brief_requires_valid_code():
    client = TestClient(app)
    r = client.post("/api/brief", json={"archetype_id": "SE_IOU", "regime": "baseline", "access_code": "BAD"})
    assert r.status_code == 403
