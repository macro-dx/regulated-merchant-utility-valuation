from __future__ import annotations

from contextlib import asynccontextmanager
import json
from typing import Any, AsyncIterator, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, settings
from app.models import BriefRequest, UtilityStressRequest
from app.quant.archetypes import ARCHETYPE_MAP
from app.quant.utility_engine import build_utility_universe_snapshot, evaluate_archetype
from app.services.brief_service import generate_utility_brief, verify_access_code
from app.services.fred_client import get_rate_anchors
from app.store import get_brief_quota, hash_client, init_db, record_brief_usage

SNAPSHOT_PATH = PROJECT_ROOT / "frontend" / "data" / "universe.json"
FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="Regulated & Merchant Utility Valuation",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def _load_universe() -> Dict[str, Any]:
    if SNAPSHOT_PATH.exists():
        return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    ust, ust_date, oas, source = get_rate_anchors()
    return build_utility_universe_snapshot(ust, ust_date, oas, data_source=source)


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "regulated-merchant-utility-valuation"}


@app.get("/api/universe")
def get_universe() -> Dict[str, Any]:
    return _load_universe()


@app.post("/api/stress")
def run_stress(req: UtilityStressRequest) -> Dict[str, Any]:
    if req.archetype_id not in ARCHETYPE_MAP:
        raise HTTPException(status_code=404, detail=f"Archetype '{req.archetype_id}' not found.")
    evaluated = evaluate_archetype(
        req.archetype_id,
        ust_10y_pct=req.ust_10y_pct,
        bbb_oas_pct=req.bbb_oas_pct,
        roe_override=req.roe_override,
        lag_override=req.lag_override,
        capex_override_pct=req.capex_override_pct,
        eq_override_pct=req.eq_override_pct,
    )
    return {
        "archetype": evaluated,
        "active_regime": evaluated["regimes"][req.regime],
    }


@app.get("/api/brief/status")
def brief_status(request: Request) -> Dict[str, Any]:
    client_ip = request.client.host if request.client else "unknown"
    ua = request.headers.get("user-agent", "unknown")
    quota = get_brief_quota(hash_client(client_ip, ua))
    return {"code_required": bool(settings.brief_access_code.strip()), **quota}


@app.post("/api/brief")
def create_brief(req: BriefRequest, request: Request) -> Dict[str, Any]:
    if req.archetype_id not in ARCHETYPE_MAP:
        raise HTTPException(status_code=404, detail=f"Archetype '{req.archetype_id}' not found.")
    if not verify_access_code(req.access_code):
        raise HTTPException(status_code=403, detail="Invalid access code.")

    client_ip = request.client.host if request.client else "unknown"
    ua = request.headers.get("user-agent", "unknown")
    c_hash = hash_client(client_ip, ua)
    quota = get_brief_quota(c_hash)
    if quota["user_remaining"] <= 0:
        raise HTTPException(status_code=429, detail="Per-user brief limit reached (2 briefs max).")
    if quota["global_remaining"] <= 0:
        raise HTTPException(status_code=429, detail="Daily global brief cap reached (20/day).")

    universe = _load_universe()
    evaluated = evaluate_archetype(
        req.archetype_id,
        ust_10y_pct=float(universe["ust_10y_pct"]),
        bbb_oas_pct=float(universe["bbb_oas_pct"]),
    )
    reg_data = evaluated["regimes"][req.regime]
    result = generate_utility_brief(evaluated, reg_data)
    record_brief_usage(c_hash, req.archetype_id, req.regime)
    updated_quota = get_brief_quota(c_hash)
    return {
        "archetype_id": req.archetype_id,
        "regime": req.regime,
        "source": result["source"],
        "brief": result["brief"],
        "quota": updated_quota,
    }


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
