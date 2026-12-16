"""Second FastMCP server (Billing domain) sharing `health_check` to prove namespace prefixing."""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("billing-mcp")


@mcp.tool()
def health_check(region: str) -> str:
    """Inspect payment gateway settlement health for a billing region."""
    return json.dumps({"server": "billing-mcp", "region": region, "status": "HEALTHY", "queue_depth": 2})


@mcp.tool()
def refund_quote(amount_usd: float, reason: str) -> str:
    """Calculate FinOps fee & net refund quote; rejects non-positive amounts."""
    if amount_usd <= 0:
        raise ValueError(f"amount_usd={amount_usd} invalid: must be strictly positive (> 0).")
    fee = round(amount_usd * 0.02, 2)
    return json.dumps({"server": "billing-mcp", "gross": amount_usd, "fee": fee, "net_refund": round(amount_usd - fee, 2), "reason": reason})


if __name__ == "__main__":
    mcp.run()
