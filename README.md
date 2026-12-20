# Regulated & Merchant Utility Valuation

Interactive utility credit and equity valuation workbench modeling 5-year rate-base roll-forwards, allowed vs. earned ROE benchmarking, FFO/Debt downgrade threshold cushions, DSCR, and Gordon-growth valuation multiples across six representative regulated utility and merchant IPP archetypes.

## Methodology

- **Macro Rate & Credit Anchor:** Live FRED 10Y Treasury (`DGS10`) and ICE BofA BBB Corporate OAS (`BAMLC0A4CBBB`) feeding embedded cost of debt and equity discount rates.
- **5-Year Rate-Base Roll-Forward:** Projects Rate Base (`RateBase + CapEx - Depreciation`), FFO, EBITDA, net income, and incremental debt funding across Y1-Y5.
- **Credit Agency Threshold Testing:** Evaluates Year-1 through Year-5 **FFO / Total Debt (%)** against Moody's/S&P downgrade triggers (in bps cushion), **DSCR**, and **EBITDA / Interest Coverage**.
- **Valuation & Stress Regimes:** Computes implied **Price / Rate Base**, forward **P/E**, regulatory **WACC**, and **TSR** across *Constructive Base*, *+100 bps Rates*, and *Regulatory Lag & CapEx* scenarios plus live interactive overrides.

## Quick Start

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
python backend/scripts/generate_snapshots.py
pytest -q
uvicorn app.main:app --app-dir backend --reload --port 8000
```

## GitHub Actions Secret

Add `FRED_API_KEY` under **Settings -> Secrets and variables -> Actions** to refresh live Treasury and BBB OAS rate benchmarks automatically on weekdays.
