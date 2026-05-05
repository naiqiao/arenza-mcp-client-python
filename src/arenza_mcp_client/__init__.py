"""arenza-mcp-client — Python client for the Arenza MCP server (mcp.arenza.ai).

[Arenza](https://arenza.ai) is a Generative Engine Optimization (GEO) platform
that measures how 6 leading AI assistants — ChatGPT, Claude, Gemini, Perplexity,
Copilot, and Grok — describe brands across multiple markets. This client wraps
the JSON-RPC Model Context Protocol server so Python apps, scripts, and AI
agents can read AI-visibility metrics, brand mentions, GEO opportunities, and
ship measurement-led fixes back to the Arenza dashboard.

Quick start:

    from arenza_mcp_client import ArenzaMCPClient

    client = ArenzaMCPClient(token="...")
    brands = client.list_brands()
    overview = client.get_brand_overview(brand_id=brands[0].id)

For full docs see https://github.com/naiqiao/arenza-mcp-client-python.
"""

from .client import ArenzaMCPClient, AsyncArenzaMCPClient
from .types import (
    ArenzaMCPClientOptions,
    Brand,
    BrandOverview,
    Competitor,
    CompetitorSuggestion,
    Opportunity,
    Prompt,
    PromptSuggestion,
)

__version__ = "0.1.0"

__all__ = [
    "ArenzaMCPClient",
    "AsyncArenzaMCPClient",
    "ArenzaMCPClientOptions",
    "Brand",
    "BrandOverview",
    "Competitor",
    "CompetitorSuggestion",
    "Opportunity",
    "Prompt",
    "PromptSuggestion",
    "__version__",
]
