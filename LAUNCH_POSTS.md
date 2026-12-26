# Ready-to-Post Launch Drafts (Zero-Spend User Acquisition)

Copy, tweak anything you want, and post in 1–2 communities first to get your first 5–10 real users and honest feedback!

---

## 1. Hacker News — `Show HN`
**Title:** `Show HN: Free API + MCP tool that turns raw SEC EDGAR XBRL into clean JSON`

**Body:**
> I got tired of AI agents wasting thousands of tokens (and tripping over inconsistent US-GAAP tags) when reading raw SEC EDGAR `companyfacts` JSON.
>
> So I built a small deterministic REST API + zero-dependency MCP wrapper:
> - Pass a ticker (`GET /v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps`) or CIK
> - Resolves variant US-GAAP tags (e.g. `RevenueFromContractWithCustomerExcludingAssessedTax` vs `Revenues` vs `SalesRevenueNet`)
> - Returns normalized JSON with exact unit, fiscal year, period, form, filing date, and `source_tag`
>
> Live docs: https://sec-edgar-xbrl-normalizer.onrender.com/docs  
> GitHub + MCP wrapper: https://github.com/bladesofhammer-cell/sec-edgar-xbrl-normalizer  
> Free tier on RapidAPI (100 req/mo): https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer
>
> What financial metrics or edge cases (cash flow, restatements, bank filings, etc.) would actually make this useful in your workflow?

---

## 2. Reddit (`r/algotrading`, `r/SideProject`, `r/LocalLLaMA`)
**Title:** `I built a free API + MCP tool that cleans up raw SEC EDGAR filings into simple JSON for AI agents`

**Body:**
> Raw SEC EDGAR `companyfacts` files are huge and every company uses slightly different XBRL tags for the same metric. I shipped a lightweight open-source FastAPI wrapper (plus a tiny `mcp_server.py` with zero extra deps) that normalizes 9 core metrics (`revenue`, `net_income`, `operating_income`, `gross_profit`, `total_assets`, `total_liabilities`, `stockholders_equity`, `cash_and_equivalents`, `diluted_eps`) with source filing metadata.
>
> Try it right now on Apple's latest 10-K:  
> `https://sec-edgar-xbrl-normalizer.onrender.com/v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps`
>
> Repo & MCP setup: https://github.com/bladesofhammer-cell/sec-edgar-xbrl-normalizer  
> Free 100 calls/mo on RapidAPI: https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer
>
> Happy to add whatever metric or filing format is missing—drop a comment or GitHub issue with what you need!

---

## 3. Short X / Discord Post
> Built a tiny free API + MCP server that turns messy SEC EDGAR XBRL filings into clean JSON for AI agents.
>
> One call: `/v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps` → exact FY numbers + filing date + source tag.
>
> GitHub + MCP: https://github.com/bladesofhammer-cell/sec-edgar-xbrl-normalizer  
> Free tier (100/mo): https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer
>
> Looking for 5 devs to break it & tell me which metric to add next!

---

## 4. Check Your Real Usage Anytime
Open: `https://sec-edgar-xbrl-normalizer.onrender.com/v1/metrics`  
You'll see live `total_requests`, `endpoint_counts`, `top_tickers`, and cache hit/miss stats!
