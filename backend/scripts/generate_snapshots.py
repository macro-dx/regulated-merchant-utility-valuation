from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.quant.utility_engine import build_utility_universe_snapshot  # noqa: E402
from app.services.fred_client import get_rate_anchors  # noqa: E402


def main() -> None:
    ust_10y, ust_date, bbb_oas, data_source = get_rate_anchors()
    snapshot = build_utility_universe_snapshot(
        ust_10y_pct=ust_10y,
        ust_date=ust_date,
        bbb_oas_pct=bbb_oas,
        data_source=data_source,
    )
    snapshot["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out_path = PROJECT_ROOT / "frontend" / "data" / "universe.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(
        f"Wrote {out_path} | 10Y UST {ust_10y:.2f}% ({ust_date}) | "
        f"BBB OAS {bbb_oas:.2f}% | {snapshot['archetype_count']} archetypes"
    )


if __name__ == "__main__":
    main()
