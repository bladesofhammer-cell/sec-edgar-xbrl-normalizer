"""Ticker-to-CIK lookup helper backed by SEC EDGAR's official company_tickers.json."""

from __future__ import annotations

import os
import time
from typing import Any, Optional

import httpx
from fastapi import HTTPException

SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_USER_AGENT = os.getenv(
    "SEC_USER_AGENT",
    "SEC-EDGAR-XBRL-Normalizer/1.0 (contact@example.com)",
)
TICKER_CACHE_TTL = int(os.getenv("TICKER_CACHE_TTL", "86400"))  # 24 hours

_ticker_cache: dict[str, str] = {}
_ticker_cache_expiry: float = 0.0


def build_ticker_map(raw_tickers: dict[str, Any]) -> dict[str, str]:
    """Convert SEC company_tickers.json payload into UPPER_TICKER -> 10-digit CIK."""
    mapping: dict[str, str] = {}
    for entry in raw_tickers.values():
        if not isinstance(entry, dict):
            continue
        ticker = str(entry.get("ticker", "")).strip().upper()
        cik_raw = entry.get("cik_str")
        if ticker and cik_raw is not None:
            mapping[ticker] = str(cik_raw).zfill(10)
    return mapping


async def resolve_ticker_to_cik(symbol: str) -> str:
    """Resolve a US stock ticker (e.g. AAPL) to its 10-digit zero-padded SEC CIK."""
    global _ticker_cache, _ticker_cache_expiry
    ticker = symbol.strip().upper()
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker symbol cannot be empty.")

    if not _ticker_cache or time.time() >= _ticker_cache_expiry:
        headers = {"User-Agent": SEC_USER_AGENT}
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(SEC_TICKERS_URL, headers=headers)
            except httpx.RequestError as exc:
                raise HTTPException(
                    status_code=502,
                    detail=f"Failed to fetch SEC ticker list: {exc}",
                )
            if resp.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail=f"SEC ticker list returned status {resp.status_code}",
                )
            _ticker_cache = build_ticker_map(resp.json())
            _ticker_cache_expiry = time.time() + TICKER_CACHE_TTL

    cik = _ticker_cache.get(ticker)
    if not cik:
        raise HTTPException(
            status_code=404,
            detail=f"Ticker '{ticker}' not found in SEC EDGAR.",
        )
    return cik
