from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class UtilityStressRequest(BaseModel):
    archetype_id: str
    regime: Literal["baseline", "rates", "lag"] = "baseline"
    ust_10y_pct: float = Field(default=4.99, ge=1.0, le=12.0)
    bbb_oas_pct: float = Field(default=1.15, ge=0.4, le=8.0)
    roe_override: Optional[float] = Field(default=None, ge=6.0, le=18.0)
    lag_override: Optional[float] = Field(default=None, ge=0.0, le=3.0)
    capex_override_pct: Optional[float] = Field(default=None, ge=3.0, le=20.0)
    eq_override_pct: Optional[float] = Field(default=None, ge=30.0, le=65.0)


class BriefRequest(BaseModel):
    archetype_id: str
    regime: Literal["baseline", "rates", "lag"] = "baseline"
    access_code: str = Field(..., min_length=1, max_length=64)
