"""Public types for arenza-mcp-client.

Mirrors the JSON-RPC tool result shapes from the Arenza MCP server
(``mcp.arenza.ai``). Keeping these as ``dataclass`` instances (with
``from_dict`` constructors) keeps the dependency footprint at zero
non-stdlib packages while still giving users IDE autocomplete and
mypy-checkable shapes.

When the server adds fields, this file is bumped first so consumers
see the new fields via type completion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, TypedDict

# ────────────────────────────────────────────────────────────────────
# Client construction
# ────────────────────────────────────────────────────────────────────


class ArenzaMCPClientOptions(TypedDict, total=False):
    """Constructor options for :class:`ArenzaMCPClient`.

    Attributes:
        token: API token from https://app.arenza.ai/settings/api (required).
        endpoint: Override the MCP endpoint (default ``https://mcp.arenza.ai/rpc``).
        timeout: Per-request timeout in seconds (default ``30.0``).
    """

    token: str
    endpoint: str
    timeout: float


# ────────────────────────────────────────────────────────────────────
# Domain models
# ────────────────────────────────────────────────────────────────────


Region = Literal["global", "chuhai"]
PromptIntent = Literal["discovery", "comparison", "how_to", "integration", "pricing"]
OpportunityType = Literal[
    "wrong_claim", "missing_canonical_page", "listicle_gap", "discussion_seed"
]
OpportunitySeverity = Literal["critical", "high", "medium", "low"]
LLMName = Literal["chatgpt", "claude", "gemini", "perplexity", "copilot", "grok"]


@dataclass
class Brand:
    """A brand tracked in the authenticated tenant's portfolio."""

    id: str
    name: str
    domain: str
    region: Region
    created_at: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Brand":
        return cls(
            id=data["id"],
            name=data["name"],
            domain=data["domain"],
            region=data.get("region", "global"),
            created_at=data["created_at"],
        )


@dataclass
class BrandOverview:
    """Aggregate visibility + accuracy snapshot for one brand."""

    brand_id: str
    share_of_voice: float
    wrong_claims: int
    mentions_per_llm: Dict[str, int]
    last_scan_at: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BrandOverview":
        return cls(
            brand_id=data["brand_id"],
            share_of_voice=float(data["share_of_voice"]),
            wrong_claims=int(data["wrong_claims"]),
            mentions_per_llm=dict(data.get("mentions_per_llm", {})),
            last_scan_at=data["last_scan_at"],
        )


@dataclass
class Prompt:
    """An AI-assistant prompt probed for a brand, with mention rates per LLM."""

    id: str
    brand_id: str
    text: str
    intent: PromptIntent
    branded: bool
    mention_rate_by_llm: Dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Prompt":
        return cls(
            id=data["id"],
            brand_id=data["brand_id"],
            text=data["text"],
            intent=data["intent"],
            branded=bool(data["branded"]),
            mention_rate_by_llm=dict(data.get("mention_rate_by_llm", {})),
        )


@dataclass
class Opportunity:
    """A measurement-led GEO opportunity (always anchored to a finding)."""

    id: str
    brand_id: str
    type: OpportunityType
    severity: OpportunitySeverity
    description: str
    done: bool
    linked_claim_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Opportunity":
        return cls(
            id=data["id"],
            brand_id=data["brand_id"],
            type=data["type"],
            severity=data["severity"],
            description=data["description"],
            done=bool(data["done"]),
            linked_claim_id=data.get("linked_claim_id"),
        )


@dataclass
class Competitor:
    """A competitor brand tracked alongside a primary brand."""

    id: str
    brand_id: str
    name: str
    domain: str
    added_at: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Competitor":
        return cls(
            id=data["id"],
            brand_id=data["brand_id"],
            name=data["name"],
            domain=data["domain"],
            added_at=data["added_at"],
        )


@dataclass
class CompetitorSuggestion:
    """An LLM-suggested competitor that has not yet been added."""

    name: str
    domain: str
    rationale: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CompetitorSuggestion":
        return cls(name=data["name"], domain=data["domain"], rationale=data["rationale"])


@dataclass
class PromptSuggestion:
    """An LLM-generated buyer-perspective prompt suggestion."""

    text: str
    intent: PromptIntent
    unbranded: bool

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PromptSuggestion":
        return cls(
            text=data["text"],
            intent=data["intent"],
            unbranded=bool(data["unbranded"]),
        )


@dataclass
class GeoArticle:
    """A draft GEO article anchored to a specific finding."""

    title: str
    body: str
    sources: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GeoArticle":
        return cls(
            title=data["title"],
            body=data["body"],
            sources=list(data.get("sources", [])),
        )


__all__ = [
    "ArenzaMCPClientOptions",
    "Brand",
    "BrandOverview",
    "Competitor",
    "CompetitorSuggestion",
    "GeoArticle",
    "LLMName",
    "Opportunity",
    "OpportunitySeverity",
    "OpportunityType",
    "Prompt",
    "PromptIntent",
    "PromptSuggestion",
    "Region",
]
