"""Mock Razorpay MCP server (test mode). No real money moves, no network calls.

Exposes the Razorpay MCP tool `create_payment_link` over streamable HTTP at
http://localhost:8765/mcp and a test dashboard at http://localhost:8765/dashboard.
Created links are kept in links.json next to this file.
"""
import html
import json
import secrets
import time
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

STORE = Path(__file__).with_name("links.json")
PORT = 8765

mcp = FastMCP("razorpay", host="127.0.0.1", port=PORT, stateless_http=True)


def _load() -> list[dict]:
    try:
        return json.loads(STORE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(links: list[dict]) -> None:
    STORE.write_text(json.dumps(links, indent=2))


@mcp.tool(description=(
    "Create a Razorpay payment link (TEST MODE mock). amount is in paise "
    "(49900 = Rs 499). currency defaults to INR. description is shown on the "
    "link. Returns id, short_url and status."
))
def create_payment_link(
    amount: int,
    description: str,
    currency: str = "INR",
    reference_id: str = "",
    customer_name: str = "",
) -> dict:
    if amount < 100:
        return {"error": {"code": "BAD_REQUEST_ERROR", "description": "amount must be at least 100 paise"}}
    link_id = "plink_test_" + secrets.token_hex(7)
    link = {
        "id": link_id,
        "short_url": f"https://rzp.io/rzp/test_{link_id[-8:]}",
        "status": "created",
        "amount": amount,
        "currency": currency,
        "description": description,
        "reference_id": reference_id,
        "customer": {"name": customer_name},
        "mode": "test",
        "created_at": int(time.time()),
    }
    links = _load()
    links.append(link)
    _save(links)
    return link


@mcp.custom_route("/dashboard", methods=["GET"])
async def dashboard(_: Request) -> HTMLResponse:
    rows = "".join(
        "<tr><td>{}</td><td>&#8377;{:.2f}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            html.escape(l["id"]), l["amount"] / 100, html.escape(l["currency"]),
            html.escape(l["description"]), html.escape(l["short_url"]),
            time.strftime("%d %b %H:%M:%S", time.localtime(l["created_at"])),
        )
        for l in reversed(_load())
    ) or '<tr><td colspan="6">No payment links yet</td></tr>'
    return HTMLResponse(
        "<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=5>"
        "<title>Razorpay test dashboard (mock)</title>"
        "<style>body{font:15px system-ui;margin:32px;background:#f6f8fc}"
        "h1{font-size:22px}span{background:#ffb703;padding:2px 8px;border-radius:6px;font-size:13px}"
        "table{border-collapse:collapse;width:100%;background:#fff}"
        "td,th{border:1px solid #dde3ee;padding:8px;text-align:left}th{background:#0b2a5b;color:#fff}</style>"
        "<h1>Payment Links <span>TEST MODE</span></h1>"
        "<table><tr><th>Link ID</th><th>Amount</th><th>Currency</th><th>Description</th>"
        f"<th>Short URL</th><th>Created</th></tr>{rows}</table>"
    )


@mcp.custom_route("/links", methods=["GET"])
async def links_json(_: Request) -> JSONResponse:
    return JSONResponse(_load())


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
