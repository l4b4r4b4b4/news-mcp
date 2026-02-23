"""News MCP - Agentic NewsAPI.org MCP Server with RefCache and Langfuse Tracing.

This module creates and configures the FastMCP server providing NewsAPI.org
integration tools with intelligent caching, article versioning, ChromaDB
semantic search, and optional Supabase persistence.

Features:
- NewsAPI.org search tools (headlines, everything, sources)
- Full article content extraction via trafilatura
- Article versioning (track content changes over time)
- ChromaDB semantic search with auto-index-on-search
- Reference-based caching for large results (mcp-refcache)
- Langfuse tracing integration for observability

Usage:
    # Run with typer CLI
    uvx news-mcp stdio           # Local CLI mode
    uvx news-mcp streamable-http # Remote/Docker mode

    # Or with uv
    uv run news-mcp stdio
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP
from mcp_refcache import PreviewConfig, PreviewStrategy, RefCache
from mcp_refcache.fastmcp import cache_instructions, register_admin_tools

from app.prompts import langfuse_guide, template_guide
from app.tools import (
    create_get_cached_result,
    create_health_check,
    enable_test_context,
    get_trace_info,
    reset_test_context,
    set_test_context,
)
from app.tracing import TracedRefCache

# =============================================================================
# Initialize FastMCP Server
# =============================================================================

mcp = FastMCP(
    name="News MCP",
    instructions=f"""Agentic NewsAPI.org MCP server with semantic search, article versioning,
ChromaDB retrieval, and optional Supabase persistence.

This server provides tools for searching and discovering news content with
intelligent caching to respect the NewsAPI.org free-tier limit (100 req/day).

Search Tools (planned):
- search_headlines: Top headlines by country/category/source (cached 30min)
- search_everything: Full-text article search with date ranges (cached 1h)
- list_sources: Available news sources with metadata (cached 24h)

Article Extraction & Versioning (planned):
- get_article_content: Extract full article text from URL (cached permanently, versioned)
- get_article_versions: List all versions of an article by URL

Semantic Search Tools (planned):
- warmup_semantic_search: Pre-load embedding model (~270MB on first run)
- semantic_search_articles: Natural language search (auto-indexes missing articles)
- index_source_articles: Bulk-index recent articles from a source
- get_indexed_articles: List articles in the vector database
- delete_indexed_article: Remove an article from the index

Cache Management:
- get_cached_result: Retrieve or paginate through cached results
- Admin tools available for cache inspection and management

Tracing (Langfuse):
- enable_test_context: Enable/disable test context for tracing demos
- set_test_context: Set test context values (user_id, session_id, etc.)
- reset_test_context: Reset test context to defaults
- get_trace_info: Get current Langfuse tracing status

Configuration:
- NEWS_API_KEY: Required for all NewsAPI search tools
- CHROMA_HOST/CHROMA_PORT: ChromaDB server for semantic search (default: localhost:8100)
- SUPABASE_URL/SUPABASE_KEY: Optional persistent storage for articles and versions

{cache_instructions()}
""",
)

# =============================================================================
# Initialize RefCache with Langfuse Tracing
# =============================================================================

# Create the base RefCache instance
_cache = RefCache(
    name="news-mcp",
    default_ttl=3600,  # 1 hour TTL
    preview_config=PreviewConfig(
        max_size=2048,  # Max 2048 tokens in previews
        default_strategy=PreviewStrategy.SAMPLE,  # Sample large collections
    ),
)

# Wrap with TracedRefCache for Langfuse observability
cache = TracedRefCache(_cache)

# =============================================================================
# Create Bound Tool Functions
# =============================================================================

# These are created with factory functions and bound to the cache instance.
# We keep references for testing and re-export them as module attributes.
get_cached_result = create_get_cached_result(cache)
health_check = create_health_check(_cache)

# =============================================================================
# Register Tools
# =============================================================================

# Context management tools
mcp.tool(enable_test_context)
mcp.tool(set_test_context)
mcp.tool(reset_test_context)
mcp.tool(get_trace_info)

# Cache-bound tools (using pre-created module-level functions)
mcp.tool(get_cached_result)
mcp.tool(health_check)

# =============================================================================
# Admin Tools (Permission-Gated)
# =============================================================================


async def is_admin(ctx: Any) -> bool:
    """Check if the current context has admin privileges.

    Override this in your own server with proper auth logic.
    """
    # Demo: No admin access by default
    return False


# Register admin tools with the underlying cache (not the traced wrapper)
_admin_tools = register_admin_tools(
    mcp,
    _cache,
    admin_check=is_admin,
    prefix="admin_",
    include_dangerous=False,
)

# =============================================================================
# Register Prompts
# =============================================================================


@mcp.prompt
def _template_guide() -> str:
    """Guide for using this MCP server template."""
    return template_guide()


@mcp.prompt
def _langfuse_guide() -> str:
    """Guide for using Langfuse tracing with this server."""
    return langfuse_guide()
