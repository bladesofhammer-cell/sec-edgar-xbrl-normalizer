"""SEC EDGAR XBRL companyfacts normalizer."""

from __future__ import annotations

from typing import Any

METRIC_TAGS: dict[str, list[str]] = {
    "revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
    ],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "operating_income": ["OperatingIncomeLoss"],
    "gross_profit": ["GrossProfit"],
    "total_assets": ["Assets"],
    "total_liabilities": ["Liabilities"],
    "stockholders_equity": [
        "StockholdersEquity",
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    ],
    "cash_and_equivalents": [
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    ],
    "diluted_eps": ["EarningsPerShareDiluted"],
}


def normalize_companyfacts(
    raw: dict[str, Any],
    metrics: list[str] | None = None,
    form: str | None = "10-K",
    latest_only: bool = True,
) -> dict[str, Any]:
    """Normalize raw SEC EDGAR companyfacts JSON into clean structured facts."""
    cik = str(raw.get("cik", "")).zfill(10)
    entity_name = raw.get("entityName", "")
    facts = raw.get("facts", {})
    us_gaap = facts.get("us-gaap", {})

    if metrics is None:
        metrics = list(METRIC_TAGS.keys())

    result_metrics: dict[str, Any] = {}
    missing_metrics: list[str] = []

    for metric in metrics:
        tags = METRIC_TAGS.get(metric, [])
        found = False
        for tag in tags:
            if tag not in us_gaap:
                continue
            tag_data = us_gaap[tag]
            units = tag_data.get("units", {})
            all_facts: list[dict[str, Any]] = []
            for unit, facts_list in units.items():
                for fact in facts_list:
                    if form is not None and fact.get("form") != form:
                        continue
                    f = dict(fact)
                    f["unit"] = unit
                    f["source_tag"] = tag
                    all_facts.append(f)
            if all_facts:
                # Sort by end date descending, then filed date descending
                all_facts.sort(
                    key=lambda x: (x.get("end", ""), x.get("filed", "")),
                    reverse=True,
                )
                if latest_only:
                    result_metrics[metric] = all_facts[0]
                else:
                    result_metrics[metric] = all_facts
                found = True
                break
        if not found:
            missing_metrics.append(metric)

    return {
        "cik": cik,
        "entity_name": entity_name,
        "metrics": result_metrics,
        "missing_metrics": missing_metrics,
    }
