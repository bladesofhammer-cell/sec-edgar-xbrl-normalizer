# SEC EDGAR XBRL Normalizer API

Deterministic REST API that converts raw SEC EDGAR XBRL `companyfacts` JSON into clean, normalized financial metrics (`revenue`, `net_income`, `operating_income`, `gross_profit`, `total_assets`, `total_liabilities`, `stockholders_equity`, `cash_and_equivalents`, `diluted_eps`) with unit, period, form, and filing metadata—built for AI agents and fintech developers.

## Endpoints
- `GET /health` & `GET /v1/health` — Public health check
- `GET /v1/companyfacts/{cik}?metrics=revenue,net_income&form=10-K&latest_only=true` — Fetch from SEC EDGAR (cached) and normalize
- `POST /v1/normalize` — Normalize a supplied SEC `companyfacts` JSON payload
- `GET /v1/metrics` — In-memory cache stats (`size`, `hits`, `misses`, `ttl`)
- `GET /docs` — Interactive OpenAPI documentation (includes x402 `402 Payment Required` spec)

## Run Locally
```bash
pip install -r requirements.txt
uvicorn api:app --host 127.0.0.1 --port 8000
```

## Deploy (Docker / Render / Railway / Fly.io)
Includes a production-ready `Dockerfile`. Set `SEC_USER_AGENT` to your app name and contact email before going live. To enable pay-per-call **x402** payments, configure the variables in `.env.example`.

## Tests (offline)
```bash
python -m unittest discover -s . -v
```
