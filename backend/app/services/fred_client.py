from __future__ import annotations

from datetime import datetime, timezone
from typing import Tuple

import httpx

from app.config import settings
from app.quant.archetypes import BASE_BBB_OAS, BASE_UST_10Y

FRED_OBS_URL = "https://api.stlouisfed.org/fred/series/observations"


def _fetch_latest_fred(series_id: str, timeout: float = 10.0) -> Tuple[float | None, str | None]:
    if not settings.fred_api_key:
        return None, None
    params = {
        "series_id": series_id,
        "api_key": settings.fred_api_key,
        "file_type": "json",
        "sort_order": "desc",
        "limit": 10,
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(FRED_OBS_URL, params=params)
            resp.raise_for_status()
            payload = resp.json()
        for obs in payload.get("observations", []):
            val = obs.get("value")
            if val not in (None, "", "."):
                return float(val), str(obs.get("date"))
    except Exception:
        return None, None
    return None, None


def get_rate_anchors() -> Tuple[float, str, float, str]:
    ust_val, ust_date = _fetch_latest_fred("DGS10")
    oas_val, _ = _fetch_latest_fred("BAMLC0A4CBBB")

    bbb_oas = round(oas_val, 2) if oas_val is not None else BASE_BBB_OAS
    if ust_val is not None and ust_date is not None:
        return (
            round(ust_val, 2),
            ust_date,
            bbb_oas,
            "FRED 10Y Treasury (DGS10), ICE BofA BBB OAS & Public Regulatory Benchmarks",
        )
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return (
        BASE_UST_10Y,
        today,
        bbb_oas,
        "Public Regulatory Benchmarks (Baseline 10Y Treasury Anchor)",
    )
