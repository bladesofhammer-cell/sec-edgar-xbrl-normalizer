"""FastAPI application for SEC EDGAR XBRL normalizer."""

from __future__ import annotations

import os
import time
from typing import Any, Optional

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.openapi.utils import get_openapi
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from normalizer import normalize_companyfacts
from tickers import resolve_ticker_to_cik
from x402_payment import is_x402_enabled, x402_middleware

# Configuration
SEC_USER_AGENT = os.getenv(
    "SEC_USER_AGENT",
    "SEC-EDGAR-XBRL-Normalizer/1.0 (contact@example.com)",
)
CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))  # seconds
SEC_BASE_URL = "https://data.sec.gov/api/xbrl/companyfacts"

app = FastAPI(
    title="SEC EDGAR XBRL Normalizer",
    description=(
        "Normalize SEC EDGAR XBRL companyfacts data. "
        "When X402_ENABLED=true, /v1 endpoints require an x402 payment token "
        "in the X-PAYMENT header or x402_token query parameter."
    ),
    version="1.0.0",
)

app.middleware("http")(x402_middleware)

# In-memory TTL cache & lightweight usage analytics
_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_hits = 0
_cache_misses = 0
_total_requests = 0
_ticker_counts: dict[str, int] = {}
_endpoint_counts: dict[str, int] = {}


def _record_usage(endpoint: str, ticker: Optional[str] = None) -> None:
    global _total_requests
    _total_requests += 1
    _endpoint_counts[endpoint] = _endpoint_counts.get(endpoint, 0) + 1
    if ticker:
        t = ticker.strip().upper()
        _ticker_counts[t] = _ticker_counts.get(t, 0) + 1


def _get_from_cache(cik: str) -> Optional[dict[str, Any]]:
    """Retrieve raw companyfacts from cache if not expired."""
    global _cache_hits, _cache_misses
    if cik in _cache:
        expiry, data = _cache[cik]
        if time.time() < expiry:
            _cache_hits += 1
            return data
        else:
            del _cache[cik]
    _cache_misses += 1
    return None


def _set_in_cache(cik: str, data: dict[str, Any]) -> None:
    """Store raw companyfacts in cache with TTL."""
    _cache[cik] = (time.time() + CACHE_TTL, data)


async def fetch_companyfacts(cik: str) -> dict[str, Any]:
    """Fetch raw companyfacts from SEC EDGAR.

    Args:
        cik: 10-digit zero-padded CIK.

    Returns:
        Raw companyfacts JSON as a dictionary.

    Raises:
        HTTPException: If the CIK is not found or the SEC request fails.
    """
    url = f"{SEC_BASE_URL}/CIK{cik}.json"
    headers = {"User-Agent": SEC_USER_AGENT}
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, headers=headers)
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Failed to fetch companyfacts from SEC: {exc}",
            )
        if resp.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail=f"CIK {cik} not found in SEC EDGAR",
            )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"SEC EDGAR returned status {resp.status_code}",
            )
        return resp.json()


# Pydantic models
class CompanyFacts(BaseModel):
    """Raw companyfacts JSON from SEC EDGAR."""

    cik: int
    entityName: str
    facts: dict[str, Any]

    class Config:
        extra = "allow"


class NormalizedResponse(BaseModel):
    """Normalized companyfacts response."""

    cik: str
    entity_name: str
    metrics: dict[str, Any]
    missing_metrics: list[str]


class CacheStats(BaseModel):
    """Cache and lightweight usage statistics."""

    size: int
    hits: int
    misses: int
    ttl: int
    total_requests: int = 0
    endpoint_counts: dict[str, int] = {}
    top_tickers: dict[str, int] = {}


def _parse_metrics(metrics: Optional[str]) -> Optional[list[str]]:
    """Parse a comma-separated metrics query parameter."""
    if not metrics:
        return None
    parsed = [item.strip() for item in metrics.split(",") if item.strip()]
    return parsed or None


@app.get("/health")
async def health() -> dict[str, str]:
    """Public health check endpoint."""
    return {"status": "ok"}


@app.get("/llms.txt", response_class=PlainTextResponse)
async def llms_txt() -> str:
    """Machine-readable discovery guide for AI agents and LLM crawlers."""
    base = os.getenv("PUBLIC_BASE_URL", "https://sec-edgar-xbrl-normalizer.onrender.com").rstrip("/")
    return (
        "# SEC EDGAR XBRL Normalizer API\n\n"
        "> Deterministic REST API that converts raw SEC EDGAR XBRL companyfacts JSON into clean, "
        "normalized US financial metrics with source filing metadata.\n\n"
        "## Primary Endpoints\n"
        f"- Ticker lookup: GET {base}/v1/ticker/{{symbol}}?metrics=revenue,net_income,diluted_eps&form=10-K&latest_only=true\n"
        f"- CIK lookup: GET {base}/v1/companyfacts/{{cik}}?metrics=revenue,net_income&form=10-K&latest_only=true\n"
        f"- Normalize supplied JSON: POST {base}/v1/normalize\n"
        f"- Usage & cache metrics: GET {base}/v1/metrics\n"
        f"- OpenAPI spec: {base}/openapi.json\n"
        f"- A2A Agent Card: {base}/.well-known/agent.json\n"
        f"- A2A v1.0 Agent Card: {base}/.well-known/agent-card.json\n\n"
        "## Supported Metrics\n"
        "revenue, net_income, operating_income, gross_profit, total_assets, "
        "total_liabilities, stockholders_equity, cash_and_equivalents, diluted_eps\n\n"
        "## Example Call\n"
        f"GET {base}/v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps\n\n"
        "## Discovery & Pricing\n"
        "- GitHub & zero-dependency MCP wrapper: https://github.com/bladesofhammer-cell/sec-edgar-xbrl-normalizer\n"
        "- RapidAPI (Free 100 calls/month): https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer\n"
        f"- x402 pay-per-call enabled: {str(is_x402_enabled()).lower()}\n"
    )


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots_txt() -> str:
    """Allow crawlers and point AI agents to machine-readable discovery files."""
    base = os.getenv("PUBLIC_BASE_URL", "https://sec-edgar-xbrl-normalizer.onrender.com").rstrip("/")
    return (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"# Agent & API discovery\n"
        f"# llms-txt: {base}/llms.txt\n"
        f"# agent-card: {base}/.well-known/agent.json\n"
        f"# agent-card-v1: {base}/.well-known/agent-card.json\n"
        f"# openapi: {base}/openapi.json\n"
    )


def _self_skills(base: str) -> list[dict[str, Any]]:
    """Shared A2A skill definitions reused by both agent card endpoints."""
    return [
        {
            "id": "ticker-financials",
            "name": "Get Normalized Financials by Ticker",
            "description": "Pass a US stock ticker (e.g. AAPL, MSFT) and get normalized 10-K/10-Q metrics with filing dates and US-GAAP source tags.",
            "tags": ["finance", "sec-edgar", "xbrl", "fundamentals", "stocks"],
            "examples": [f"GET {base}/v1/ticker/AAPL?metrics=revenue,net_income,diluted_eps"],
        },
        {
            "id": "normalize-companyfacts",
            "name": "Normalize Supplied companyfacts JSON",
            "description": "POST raw SEC EDGAR companyfacts JSON and receive normalized deterministic output.",
            "tags": ["xbrl", "normalization", "json"],
            "examples": [f"POST {base}/v1/normalize"],
        },
    ]


@app.get("/.well-known/agent.json")
async def agent_card() -> dict[str, Any]:
    """A2A (Agent2Agent) Agent Card describing this service's capabilities."""
    base = os.getenv("PUBLIC_BASE_URL", "https://sec-edgar-xbrl-normalizer.onrender.com").rstrip("/")
    return {
        "name": "SEC EDGAR XBRL Normalizer",
        "description": (
            "Converts raw SEC EDGAR XBRL companyfacts filings into clean, deterministic, "
            "source-traceable financial JSON by stock ticker or CIK."
        ),
        "url": base,
        "version": "1.0.0",
        "documentationUrl": f"{base}/docs",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "defaultInputModes": ["application/json", "text/plain"],
        "defaultOutputModes": ["application/json"],
        "skills": _self_skills(base),
        "discovery": {
            "llmsTxt": f"{base}/llms.txt",
            "openapi": f"{base}/openapi.json",
            "mcpRepo": "https://github.com/bladesofhammer-cell/sec-edgar-xbrl-normalizer",
            "rapidapi": "https://rapidapi.com/bladesofhammercell/api/sec-edgar-xbrl-normalizer",
        },
        "payments": {
            "x402Enabled": is_x402_enabled(),
            "freeTier": "100 requests/month via RapidAPI BASIC plan",
        },
    }


@app.get("/.well-known/agent-card.json")
async def agent_card_v1() -> dict[str, Any]:
    """A2A v1.0 Agent Card (dual-published alongside /.well-known/agent.json)."""
    base = os.getenv("PUBLIC_BASE_URL", "https://sec-edgar-xbrl-normalizer.onrender.com").rstrip("/")
    return {
        "name": "SEC EDGAR XBRL Normalizer",
        "description": (
            "Converts raw SEC EDGAR XBRL companyfacts filings into clean, deterministic, "
            "source-traceable financial JSON by stock ticker or CIK."
        ),
        "version": "1.0.0",
        "supportedInterfaces": [
            {
                "url": base,
                "protocolBinding": "HTTP+JSON",
                "protocolVersion": "1.0",
            }
        ],
        "documentationUrl": f"{base}/docs",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "defaultInputModes": ["application/json", "text/plain"],
        "defaultOutputModes": ["application/json"],
        "securitySchemes": (
            {"x402": {"type": "apiKey", "in": "header", "name": "X-PAYMENT"}}
            if is_x402_enabled()
            else {}
        ),
        "skills": _self_skills(base),
    }


@app.get("/v1/health")
async def health_v1() -> dict[str, str]:
    """Public health check endpoint under the API prefix."""
    return {"status": "ok"}


@app.get("/v1/companyfacts/{cik}", response_model=NormalizedResponse)
async def get_companyfacts(
    cik: str,
    metrics: Optional[str] = Query(
        None,
        description="Comma-separated metric names to include.",
    ),
    form: Optional[str] = Query(
        "10-K",
        description="SEC form type to filter by (e.g. 10-K, 10-Q).",
    ),
    latest_only: bool = Query(
        True,
        description="Return only the latest fact per metric.",
    ),
) -> dict[str, Any]:
    """Fetch and normalize companyfacts for a CIK."""
    _record_usage("/v1/companyfacts/{cik}")
    cik_padded = cik.zfill(10)
    raw = _get_from_cache(cik_padded)
    if raw is None:
        raw = await fetch_companyfacts(cik_padded)
        _set_in_cache(cik_padded, raw)

    return normalize_companyfacts(
        raw,
        metrics=_parse_metrics(metrics),
        form=form or None,
        latest_only=latest_only,
    )


@app.get("/v1/ticker/{symbol}", response_model=NormalizedResponse)
async def get_by_ticker(
    symbol: str,
    metrics: Optional[str] = Query(
        None,
        description="Comma-separated metric names to include (e.g. revenue,net_income,diluted_eps).",
    ),
    form: Optional[str] = Query(
        "10-K",
        description="SEC form type to filter by (e.g. 10-K, 10-Q).",
    ),
    latest_only: bool = Query(
        True,
        description="Return only the latest fact per metric.",
    ),
) -> dict[str, Any]:
    """Resolve a US stock ticker (e.g. AAPL, MSFT) and return normalized SEC EDGAR facts."""
    _record_usage("/v1/ticker/{symbol}", ticker=symbol)
    cik_padded = await resolve_ticker_to_cik(symbol)
    raw = _get_from_cache(cik_padded)
    if raw is None:
        raw = await fetch_companyfacts(cik_padded)
        _set_in_cache(cik_padded, raw)

    return normalize_companyfacts(
        raw,
        metrics=_parse_metrics(metrics),
        form=form or None,
        latest_only=latest_only,
    )


@app.post("/v1/normalize", response_model=NormalizedResponse)
async def post_normalize(
    company_facts: CompanyFacts,
    metrics: Optional[str] = Query(
        None,
        description="Comma-separated metric names to include.",
    ),
    form: Optional[str] = Query(
        "10-K",
        description="SEC form type to filter by (e.g. 10-K, 10-Q).",
    ),
    latest_only: bool = Query(
        True,
        description="Return only the latest fact per metric.",
    ),
) -> dict[str, Any]:
    """Normalize a supplied companyfacts payload."""
    _record_usage("/v1/normalize")
    return normalize_companyfacts(
        company_facts.model_dump(),
        metrics=_parse_metrics(metrics),
        form=form or None,
        latest_only=latest_only,
    )


@app.get("/v1/metrics", response_model=CacheStats)
async def get_metrics() -> CacheStats:
    """Return cache and lightweight usage statistics."""
    top = dict(sorted(_ticker_counts.items(), key=lambda kv: kv[1], reverse=True)[:10])
    return CacheStats(
        size=len(_cache),
        hits=_cache_hits,
        misses=_cache_misses,
        ttl=CACHE_TTL,
        total_requests=_total_requests,
        endpoint_counts=dict(_endpoint_counts),
        top_tickers=top,
    )


# --- A2A v1.0 HTTP+JSON Binding ---
from a2a_protocol import (
    a2a_error_response,
    build_a2a_message_response,
    extract_a2a_input,
    task_not_found_response,
)
from fastapi import Body


@app.post("/message:send")
async def a2a_message_send(body: dict[str, Any] = Body(...)) -> Any:
    """A2A v1.0 HTTP+JSON SendMessage endpoint backed by the SEC EDGAR normalizer."""
    try:
        skill, data, raw_text, context_id = extract_a2a_input(body)
    except ValueError as exc:
        return a2a_error_response(400, -32602, str(exc))

    try:
        if skill == "normalize-companyfacts" or ("facts" in data and "entityName" in data):
            metrics = data.get("metrics")
            if isinstance(metrics, str):
                metrics = _parse_metrics(metrics)
            res = normalize_companyfacts(
                data,
                metrics=metrics,
                form=data.get("form", "10-K") or None,
                latest_only=bool(data.get("latest_only", True)),
            )
            _record_usage("/message:send")
            return build_a2a_message_response(
                res,
                f"Normalized companyfacts for {res.get('entity_name', res.get('cik', 'entity'))}.",
                context_id=context_id,
            )

        ticker = data.get("ticker") or data.get("symbol") or (raw_text.split()[0] if raw_text and not raw_text.startswith("{") else None)
        cik = data.get("cik")
        metrics_param = data.get("metrics")
        if isinstance(metrics_param, list):
            metrics_param = ",".join(str(m) for m in metrics_param)
        form = str(data.get("form", "10-K") or "10-K")
        latest_only = bool(data.get("latest_only", True))

        if cik:
            res = await get_companyfacts(str(cik), metrics=metrics_param, form=form, latest_only=latest_only)
            return build_a2a_message_response(res, f"Returned normalized SEC EDGAR financials for CIK {cik}.", context_id=context_id)
        if ticker:
            sym = str(ticker).strip().upper()
            res = await get_by_ticker(sym, metrics=metrics_param, form=form, latest_only=latest_only)
            return build_a2a_message_response(res, f"Returned normalized SEC EDGAR financials for {sym}.", context_id=context_id)

        return a2a_error_response(400, -32602, "Provide 'ticker', 'cik', or raw companyfacts JSON ('facts' + 'entityName').")
    except HTTPException as exc:
        return a2a_error_response(exc.status_code, -32000, str(exc.detail))
    except ValueError as exc:
        return a2a_error_response(400, -32602, str(exc))


@app.get("/tasks/{task_id}")
async def a2a_get_task(task_id: str) -> Any:
    """A2A v1.0 GetTask endpoint (stateless agent returns TaskNotFound -32001)."""
    return task_not_found_response(task_id)


def custom_openapi() -> dict[str, Any]:
    """Add x402 payment documentation to the generated OpenAPI schema."""
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    components = schema.setdefault("components", {})
    security_schemes = components.setdefault("securitySchemes", {})
    security_schemes["X402Payment"] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-PAYMENT",
        "description": (
            "x402 payment token. Alternatively, pass the token as the "
            "`x402_token` query parameter. When X402_ENABLED=true, protected "
            "endpoints return HTTP 402 with payment instructions if the token "
            "is missing or invalid."
        ),
    }

    for path, path_item in schema.get("paths", {}).items():
        if not path.startswith("/v1/") or path == "/v1/health":
            continue
        for method, operation in path_item.items():
            if method.lower() not in {
                "get",
                "post",
                "put",
                "patch",
                "delete",
                "head",
                "options",
            }:
                continue
            if not isinstance(operation, dict):
                continue
            operation.setdefault("security", []).append({"X402Payment": []})
            responses = operation.setdefault("responses", {})
            responses.setdefault(
                "402",
                {
                    "description": "Payment Required",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "error": {
                                        "type": "string",
                                        "example": "payment_required",
                                    },
                                    "message": {"type": "string"},
                                    "x402Version": {
                                        "type": "integer",
                                        "example": 1,
                                    },
                                    "accepts": {
                                        "type": "array",
                                        "items": {"type": "object"},
                                    },
                                },
                            }
                        }
                    },
                },
            )

    schema["x-x402"] = {
        "enabled": is_x402_enabled(),
        "header": "X-PAYMENT",
        "queryParameter": "x402_token",
        "providerUrlConfigured": bool(os.getenv("X402_PROVIDER_URL")),
    }
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi
