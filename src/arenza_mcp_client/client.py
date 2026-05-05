"""ArenzaMCPClient — JSON-RPC over HTTP wrapper around the Arenza MCP server.

The MCP server speaks JSON-RPC 2.0 with method name ``tools/call`` per
the [Model Context Protocol](https://modelcontextprotocol.io) spec. This
client exposes typed Python methods that internally serialize to those
calls — so consumers get ``client.list_brands()`` instead of hand-rolling
JSON-RPC envelopes.

Both sync and async variants are provided. Pick one:

    # synchronous (scripts, cron jobs, notebooks)
    from arenza_mcp_client import ArenzaMCPClient
    client = ArenzaMCPClient(token="...")
    brands = client.list_brands()

    # asynchronous (FastAPI, ASGI agents, concurrent fan-out)
    from arenza_mcp_client import AsyncArenzaMCPClient
    async with AsyncArenzaMCPClient(token="...") as client:
        brands = await client.list_brands()
"""

from __future__ import annotations

import json
from itertools import count
from types import TracebackType
from typing import Any, Dict, List, Optional, Type

import httpx

from .types import (
    Brand,
    BrandOverview,
    Competitor,
    CompetitorSuggestion,
    GeoArticle,
    Opportunity,
    OpportunityType,
    Prompt,
    PromptIntent,
    PromptSuggestion,
)

DEFAULT_ENDPOINT = "https://mcp.arenza.ai/rpc"
DEFAULT_TIMEOUT_S = 30.0

_TOKEN_HINT = (
    "arenza-mcp-client: `token` is required. "
    "Get one at https://app.arenza.ai/settings/api"
)


def _parse_jsonrpc(payload: Dict[str, Any]) -> Any:
    """Validate a JSON-RPC envelope and return the inner JSON-decoded result.

    The MCP server returns results in the canonical MCP envelope:
    ``{ "result": { "content": [{ "type": "text", "text": "<json>" }] } }``.
    """
    if "error" in payload and payload["error"]:
        err = payload["error"]
        raise RuntimeError(
            f"Arenza MCP error {err.get('code')}: {err.get('message')}"
        )
    result = payload.get("result")
    if not isinstance(result, dict):
        raise RuntimeError("Arenza MCP: malformed result envelope")
    content = result.get("content") or []
    if not content or not isinstance(content, list):
        raise RuntimeError("Arenza MCP: empty response")
    text = content[0].get("text")
    if not text:
        raise RuntimeError("Arenza MCP: empty response")
    return json.loads(text)


# ────────────────────────────────────────────────────────────────────
# Synchronous client
# ────────────────────────────────────────────────────────────────────


class ArenzaMCPClient:
    """Synchronous client for the Arenza MCP server.

    Args:
        token: API token from https://app.arenza.ai/settings/api.
        endpoint: MCP endpoint URL. Defaults to ``https://mcp.arenza.ai/rpc``.
        timeout: Per-request timeout in seconds. Defaults to ``30.0``.
    """

    def __init__(
        self,
        token: str,
        endpoint: str = DEFAULT_ENDPOINT,
        timeout: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        if not token:
            raise ValueError(_TOKEN_HINT)
        self._token = token
        self._endpoint = endpoint
        self._timeout = timeout
        self._http = httpx.Client(timeout=timeout)
        self._ids = count(1)

    # ── lifecycle ────────────────────────────────────────────────────

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "ArenzaMCPClient":
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        self.close()

    # ── transport ────────────────────────────────────────────────────

    def _call_tool(self, name: str, args: Optional[Dict[str, Any]] = None) -> Any:
        body = {
            "jsonrpc": "2.0",
            "id": str(next(self._ids)),
            "method": "tools/call",
            "params": {"name": name, "arguments": args or {}},
        }
        res = self._http.post(
            self._endpoint,
            json=body,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "application/json",
            },
        )
        if res.status_code >= 400:
            raise RuntimeError(f"Arenza MCP HTTP {res.status_code}: {res.text}")
        return _parse_jsonrpc(res.json())

    # ── Read tools ───────────────────────────────────────────────────

    def list_brands(self) -> List[Brand]:
        """List all brands in the authenticated tenant's portfolio."""
        data = self._call_tool("list_brands")
        return [Brand.from_dict(b) for b in data]

    def get_brand_overview(self, brand_id: str) -> BrandOverview:
        """Aggregate visibility + accuracy snapshot for one brand."""
        data = self._call_tool("get_brand_overview", {"brand_id": brand_id})
        return BrandOverview.from_dict(data)

    def list_prompts(
        self, brand_id: str, intent: Optional[PromptIntent] = None
    ) -> List[Prompt]:
        """List the AI prompts probed for a brand, with mention rates per LLM."""
        args: Dict[str, Any] = {"brand_id": brand_id}
        if intent is not None:
            args["intent"] = intent
        data = self._call_tool("list_prompts", args)
        return [Prompt.from_dict(p) for p in data]

    def list_opportunities(
        self, brand_id: str, type: Optional[OpportunityType] = None
    ) -> List[Opportunity]:
        """List measurement-led GEO opportunities for a brand."""
        args: Dict[str, Any] = {"brand_id": brand_id}
        if type is not None:
            args["type"] = type
        data = self._call_tool("list_opportunities", args)
        return [Opportunity.from_dict(o) for o in data]

    def suggest_competitors(
        self, brand_id: str, count: Optional[int] = None
    ) -> List[CompetitorSuggestion]:
        """LLM-suggested competitors based on the brand description."""
        args: Dict[str, Any] = {"brand_id": brand_id}
        if count is not None:
            args["count"] = count
        data = self._call_tool("suggest_competitors", args)
        return [CompetitorSuggestion.from_dict(s) for s in data]

    def suggest_prompts(
        self,
        brand_id: str,
        competitors: Optional[List[str]] = None,
        count: Optional[int] = None,
        locale: Optional[str] = None,
    ) -> List[PromptSuggestion]:
        """LLM-generated buyer-perspective prompts (70%+ unbranded ratio enforced)."""
        args: Dict[str, Any] = {"brand_id": brand_id}
        if competitors is not None:
            args["competitors"] = competitors
        if count is not None:
            args["count"] = count
        if locale is not None:
            args["locale"] = locale
        data = self._call_tool("suggest_prompts", args)
        return [PromptSuggestion.from_dict(p) for p in data]

    # ── Write tools ──────────────────────────────────────────────────

    def add_competitor(self, brand_id: str, name: str, domain: str) -> Competitor:
        """Add a competitor to a brand's tracking list."""
        data = self._call_tool(
            "add_competitor", {"brand_id": brand_id, "name": name, "domain": domain}
        )
        return Competitor.from_dict(data)

    def dismiss_competitor(self, brand_id: str, competitor_id: str) -> Dict[str, Any]:
        """Remove a competitor (e.g. wrong suggestion)."""
        return self._call_tool(
            "dismiss_competitor",
            {"brand_id": brand_id, "competitor_id": competitor_id},
        )

    def mark_opportunity_done(self, opportunity_id: str) -> Dict[str, Any]:
        """Mark a GEO opportunity as completed."""
        return self._call_tool(
            "mark_opportunity_done", {"opportunity_id": opportunity_id}
        )

    def generate_geo_article(
        self,
        brand_id: str,
        linked_claim_id: str,
        locale: Optional[str] = None,
    ) -> GeoArticle:
        """Draft a canonical-fact article body anchored to a specific finding."""
        args: Dict[str, Any] = {
            "brand_id": brand_id,
            "linked_claim_id": linked_claim_id,
        }
        if locale is not None:
            args["locale"] = locale
        data = self._call_tool("generate_geo_article", args)
        return GeoArticle.from_dict(data)


# ────────────────────────────────────────────────────────────────────
# Async client (mirrors the sync API)
# ────────────────────────────────────────────────────────────────────


class AsyncArenzaMCPClient:
    """Asynchronous client for the Arenza MCP server.

    Identical surface to :class:`ArenzaMCPClient` — every method is
    awaitable. Use this from FastAPI, ASGI agents, or any code that
    fans out concurrent calls.
    """

    def __init__(
        self,
        token: str,
        endpoint: str = DEFAULT_ENDPOINT,
        timeout: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        if not token:
            raise ValueError(_TOKEN_HINT)
        self._token = token
        self._endpoint = endpoint
        self._timeout = timeout
        self._http = httpx.AsyncClient(timeout=timeout)
        self._ids = count(1)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "AsyncArenzaMCPClient":
        return self

    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        await self.aclose()

    async def _call_tool(
        self, name: str, args: Optional[Dict[str, Any]] = None
    ) -> Any:
        body = {
            "jsonrpc": "2.0",
            "id": str(next(self._ids)),
            "method": "tools/call",
            "params": {"name": name, "arguments": args or {}},
        }
        res = await self._http.post(
            self._endpoint,
            json=body,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "application/json",
            },
        )
        if res.status_code >= 400:
            raise RuntimeError(f"Arenza MCP HTTP {res.status_code}: {res.text}")
        return _parse_jsonrpc(res.json())

    async def list_brands(self) -> List[Brand]:
        data = await self._call_tool("list_brands")
        return [Brand.from_dict(b) for b in data]

    async def get_brand_overview(self, brand_id: str) -> BrandOverview:
        data = await self._call_tool("get_brand_overview", {"brand_id": brand_id})
        return BrandOverview.from_dict(data)

    async def list_prompts(
        self, brand_id: str, intent: Optional[PromptIntent] = None
    ) -> List[Prompt]:
        args: Dict[str, Any] = {"brand_id": brand_id}
        if intent is not None:
            args["intent"] = intent
        data = await self._call_tool("list_prompts", args)
        return [Prompt.from_dict(p) for p in data]

    async def list_opportunities(
        self, brand_id: str, type: Optional[OpportunityType] = None
    ) -> List[Opportunity]:
        args: Dict[str, Any] = {"brand_id": brand_id}
        if type is not None:
            args["type"] = type
        data = await self._call_tool("list_opportunities", args)
        return [Opportunity.from_dict(o) for o in data]

    async def suggest_competitors(
        self, brand_id: str, count: Optional[int] = None
    ) -> List[CompetitorSuggestion]:
        args: Dict[str, Any] = {"brand_id": brand_id}
        if count is not None:
            args["count"] = count
        data = await self._call_tool("suggest_competitors", args)
        return [CompetitorSuggestion.from_dict(s) for s in data]

    async def suggest_prompts(
        self,
        brand_id: str,
        competitors: Optional[List[str]] = None,
        count: Optional[int] = None,
        locale: Optional[str] = None,
    ) -> List[PromptSuggestion]:
        args: Dict[str, Any] = {"brand_id": brand_id}
        if competitors is not None:
            args["competitors"] = competitors
        if count is not None:
            args["count"] = count
        if locale is not None:
            args["locale"] = locale
        data = await self._call_tool("suggest_prompts", args)
        return [PromptSuggestion.from_dict(p) for p in data]

    async def add_competitor(
        self, brand_id: str, name: str, domain: str
    ) -> Competitor:
        data = await self._call_tool(
            "add_competitor", {"brand_id": brand_id, "name": name, "domain": domain}
        )
        return Competitor.from_dict(data)

    async def dismiss_competitor(
        self, brand_id: str, competitor_id: str
    ) -> Dict[str, Any]:
        return await self._call_tool(
            "dismiss_competitor",
            {"brand_id": brand_id, "competitor_id": competitor_id},
        )

    async def mark_opportunity_done(
        self, opportunity_id: str
    ) -> Dict[str, Any]:
        return await self._call_tool(
            "mark_opportunity_done", {"opportunity_id": opportunity_id}
        )

    async def generate_geo_article(
        self,
        brand_id: str,
        linked_claim_id: str,
        locale: Optional[str] = None,
    ) -> GeoArticle:
        args: Dict[str, Any] = {
            "brand_id": brand_id,
            "linked_claim_id": linked_claim_id,
        }
        if locale is not None:
            args["locale"] = locale
        data = await self._call_tool("generate_geo_article", args)
        return GeoArticle.from_dict(data)


__all__ = ["ArenzaMCPClient", "AsyncArenzaMCPClient"]
