"""Tiny zero-dependency stdio MCP server wrapping the live SEC EDGAR XBRL Normalizer API.

Usage:
  python mcp_server.py

Compatible with Claude Desktop, Cursor, Antigravity, and other MCP clients.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from typing import Any

API_BASE_URL = os.getenv(
    "SEC_NORMALIZER_API_URL",
    "https://sec-edgar-xbrl-normalizer.onrender.com",
).rstrip("/")

TOOLS = [
    {
        "name": "get_company_financials",
        "description": (
            "Fetch clean, normalized SEC EDGAR XBRL financial facts (revenue, net_income, "
            "operating_income, gross_profit, total_assets, total_liabilities, stockholders_equity, "
            "cash_and_equivalents, diluted_eps) for a US public company by stock ticker."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "US stock ticker, e.g. AAPL, MSFT, NVDA"},
                "metrics": {
                    "type": "string",
                    "description": "Optional comma-separated metric list (e.g. revenue,net_income,diluted_eps)",
                },
                "form": {
                    "type": "string",
                    "description": "SEC filing form filter (default 10-K, or 10-Q)",
                    "default": "10-K",
                },
                "latest_only": {
                    "type": "boolean",
                    "description": "Return only the latest period per metric (default true)",
                    "default": True,
                },
            },
            "required": ["ticker"],
        },
    }
]


def _call_api(args: dict[str, Any]) -> dict[str, Any]:
    ticker = urllib.parse.quote(str(args.get("ticker", "")).strip().upper())
    params: dict[str, str] = {
        "form": str(args.get("form", "10-K")),
        "latest_only": "true" if args.get("latest_only", True) else "false",
    }
    if args.get("metrics"):
        params["metrics"] = str(args["metrics"])
    url = f"{API_BASE_URL}/v1/ticker/{ticker}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _reply(msg_id: Any, result: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result}) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg_id = req.get("id")
        method = req.get("method", "")

        if method == "initialize":
            _reply(
                msg_id,
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "sec-edgar-xbrl-normalizer", "version": "1.0.0"},
                },
            )
        elif method == "tools/list":
            _reply(msg_id, {"tools": TOOLS})
        elif method == "tools/call":
            params = req.get("params") or {}
            name = params.get("name")
            args = params.get("arguments") or {}
            if name != "get_company_financials":
                _reply(
                    msg_id,
                    {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True},
                )
                continue
            try:
                data = _call_api(args)
                _reply(
                    msg_id,
                    {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]},
                )
            except Exception as exc:
                _reply(
                    msg_id,
                    {"content": [{"type": "text", "text": f"API error: {exc}"}], "isError": True},
                )
        elif msg_id is not None:
            _reply(msg_id, {})


if __name__ == "__main__":
    main()
