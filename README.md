# SEC EDGAR XBRL Normalizer API

**Turn giant, messy SEC EDGAR XBRL filings into clean, AI-ready financial JSON in one call.**

No scraping. No guessing which US-GAAP tag a company used (`RevenueFromContractWithCustomerExcludingAssessedTax` vs `Revenues` vs `SalesRevenueNet`). Just pass a **stock ticker** (like `AAPL`) or **CIK**, and get back normalized numbers with exact filing date, fiscal year, unit, form, and SEC accession number.

- **Live API:** `https://sec-edgar-xbrl-normalizer.onrender.com`
- **Interactive Docs:** `https://sec-edgar-xbrl-normalizer.onrender.com/docs`
- **RapidAPI (Free 100 calls/mo):** https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer

---

## Real Output Example (`GET /v1/ticker/AAPL?metrics=revenue,net_income,total_assets,diluted_eps`)

```json
{
  "cik": "0000320193",
  "entity_name": "Apple Inc.",
  "metrics": {
    "revenue": {
      "val": 478834000000,
      "unit": "USD",
      "fy": 2026,
      "fp": "FY",
      "form": "10-K",
      "filed": "2026-11-03",
      "source_tag": "RevenueFromContractWithCustomerExcludingAssessedTax"
    },
    "net_income": { "val": 132175000000, "unit": "USD", "fy": 2026, "fp": "FY", "form": "10-K" },
    "total_assets": { "val": 404548000000, "unit": "USD", "fy": 2026, "fp": "FY", "form": "10-K" },
    "diluted_eps": { "val": 8.98, "unit": "USD/shares", "fy": 2026, "fp": "FY", "form": "10-K" }
  },
  "missing_metrics": []
}
```

---

## Quickstart

### curl
```bash
curl "https://sec-edgar-xbrl-normalizer.onrender.com/v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps"
```

### Python
```python
import urllib.request, json

url = "https://sec-edgar-xbrl-normalizer.onrender.com/v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps"
data = json.loads(urllib.request.urlopen(url).read())
print(data["entity_name"], data["metrics"]["revenue"]["val"], data["metrics"]["diluted_eps"]["val"])
```

### Use as an MCP Tool (Zero extra dependencies)
Point your MCP client at `mcp_server.py` (see `mcp_manifest.json`):
```json
{
  "mcpServers": {
    "sec-edgar": {
      "command": "python",
      "args": ["mcp_server.py"],
      "env": {
        "SEC_NORMALIZER_API_URL": "https://sec-edgar-xbrl-normalizer.onrender.com"
      }
    }
  }
}
```

---

## Endpoints
| Method | Path | What it does |
|---|---|---|
| `GET` | `/v1/ticker/{symbol}` | Resolve stock ticker (e.g. `AAPL`, `MSFT`, `NVDA`) → normalized SEC facts |
| `GET` | `/v1/companyfacts/{cik}` | Fetch & normalize directly by 10-digit SEC CIK (cached 1h) |
| `POST` | `/v1/normalize` | Normalize any raw SEC `companyfacts` JSON you supply |
| `GET` | `/v1/metrics` | In-memory cache stats + request counts & top tickers |
| `GET` | `/health` | Public health check |

## Supported Metrics
`revenue`, `net_income`, `operating_income`, `gross_profit`, `total_assets`, `total_liabilities`, `stockholders_equity`, `cash_and_equivalents`, `diluted_eps`.

## Feedback / Missing Metrics?
Open a GitHub Issue telling us which **US-GAAP metric, filing form, or edge case** you want added next (e.g. cash flow statement, ratios, restatements)!

## Run Tests Locally (Offline)
```bash
pip install -r requirements.txt
python -m unittest discover -s . -v
```

## Optional x402 Pay-Per-Call Mode
Built-in `x402_payment.py` middleware supports HTTP `402 Payment Required` USDC micropayments when `X402_ENABLED=true` (see `.env.example`).

---

## Discovery & Ecosystem Links

- **Unified Hub (19 deterministic tools):** https://bladesofhammer-cell.github.io/
- **Live EDGAR 5-Year & Diff CDN Feed:** https://bladesofhammer-cell.github.io/edgar/
- **Glama MCP Server:** https://glama.ai/mcp/servers/bladesofhammer-cell/sec-edgar-xbrl-normalizer
- **RapidAPI (Free 100/mo):** https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer
- **A2A v1.0 Agent Card:** https://sec-edgar-xbrl-normalizer.onrender.com/.well-known/agent-card.json
- **a2acards.com Listing Request:** https://github.com/stliu/a2acards/issues/169
- **Agent Trust Pulse (6h uptime & latency):** https://bladesofhammer-cell.github.io/benchmark/

---

## A2A v1.0 Protocol Endpoints (`HTTP+JSON`)

- `GET /.well-known/agent-card.json` — A2A v1.0 Agent Card
- `GET /.well-known/agent.json` — Legacy A2A v0.3 Agent Card
- `POST /message:send` — Stateless A2A `SendMessage` dispatcher backed by the deterministic `/v1/*` handlers
- `GET /tasks/{id}` — Returns A2A `TaskNotFoundError` (`-32001`, HTTP `404`) because this agent is stateless
