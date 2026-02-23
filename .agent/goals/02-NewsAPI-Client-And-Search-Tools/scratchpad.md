# Goal 02: NewsAPI Client & Search Tools

> **Status**: ⚪ Not Started
> **Priority**: High
> **Created**: 2026-02-23
> **Updated**: 2026-02-23

## Overview

Build the core NewsAPI.org integration layer: an async httpx client, Pydantic models for all API responses, and MCP tools for headlines search, everything search, and source listing — all wired through RefCache for intelligent caching.

This is the foundational data-acquisition layer. Goals 03–05 all consume data that originates here.

## Success Criteria

- [ ] `app/tools/newsapi/client.py` — async httpx client wrapping all 3 NewsAPI endpoints
- [ ] `app/tools/newsapi/models.py` — Pydantic v2 models for Article, Source, API responses
- [ ] `search_headlines` MCP tool registered and working (cached 30min)
- [ ] `search_everything` MCP tool registered and working (cached 1h)
- [ ] `list_sources` MCP tool registered and working (cached 24h)
- [ ] All tools return `dict[str, Any]` (RefCache `@cache.cached` requirement)
- [ ] Graceful error handling: missing API key, rate limits, empty results
- [ ] Tests for client (mocked httpx), models (validation), and tools (integration)
- [ ] ≥73% coverage maintained

## Context & Background

### NewsAPI.org Endpoints

| Endpoint | Path | Rate | Notes |
|----------|------|------|-------|
| Top Headlines | `/v2/top-headlines` | — | By country, category, source, or query |
| Everything | `/v2/everything` | — | Full-text search, date range, sort order |
| Sources | `/v2/top-headlines/sources` | — | Available sources with metadata |

### Free Tier Constraints

- **100 requests/day** — caching is critical
- **Articles up to 1 month old** — no historical archive
- **Truncated content** (first ~200 chars) — full extraction is Goal 03
- **No commercial use** — dev/research only on free tier

### Why httpx Over newsapi-python SDK?

- httpx is async-native (our server is async)
- Better error handling and timeout control
- No abandoned SDK dependency (newsapi-python hasn't been updated)
- We control retry/backoff logic
- Smaller dependency footprint

## Constraints & Requirements

- **Hard**: NEWS_API_KEY must be configured via environment variable
- **Hard**: All tools must return `dict[str, Any]` per `.rules` MCP Tool Return Types
- **Hard**: Client must be stateless and testable (constructor injection of httpx.AsyncClient)
- **Soft**: Respect NewsAPI rate limits — cache aggressively
- **Out of Scope**: Full article content extraction (Goal 03), semantic search (Goal 04), Supabase persistence (Goal 05)

## Tasks

| Task ID | Description | Status | Depends On |
|---------|-------------|--------|------------|
| Task-01 | Pydantic models for NewsAPI data structures | ⚪ Not Started | Goal 01 |
| Task-02 | Async httpx client for NewsAPI.org | ⚪ Not Started | Task-01 |
| Task-03 | MCP search tools with RefCache integration | ⚪ Not Started | Task-02 |
| Task-04 | Tests for client, models, and tools | ⚪ Not Started | Task-03 |

## Task Details

### Task-01: Pydantic Models (`app/tools/newsapi/models.py`)

Core data structures for NewsAPI responses:

- `Article` — title, author, source, url, url_to_image, published_at, description, content (truncated)
- `Source` — id, name, description, url, category, language, country
- `ArticleSearchResponse` — status, total_results, articles list
- `SourceListResponse` — status, sources list
- `NewsAPIError` — code, message (for API error responses)

Key decisions:
- Use `HttpUrl` for URL fields where appropriate
- `published_at` as `datetime` (NewsAPI returns ISO 8601)
- `source` is a nested object in articles (`{"id": "bbc-news", "name": "BBC News"}`)
  — model as `ArticleSource` (inline lightweight model, not the full `Source`)

### Task-02: Async httpx Client (`app/tools/newsapi/client.py`)

```
class NewsAPIClient:
    def __init__(self, api_key: str, http_client: httpx.AsyncClient | None = None):
        ...

    async def get_top_headlines(self, country, category, sources, query, page_size, page) -> ArticleSearchResponse
    async def get_everything(self, query, search_in, sources, domains, from_date, to_date, language, sort_by, page_size, page) -> ArticleSearchResponse
    async def get_sources(self, category, language, country) -> SourceListResponse
```

Key decisions:
- Accept optional `httpx.AsyncClient` for testability (constructor injection)
- Create default client if none provided (with sensible timeouts)
- Raise typed exceptions: `NewsAPIAuthError`, `NewsAPIRateLimitError`, `NewsAPIError`
- Base URL: `https://newsapi.org`
- Auth via `X-Api-Key` header (not query param — more secure)

### Task-03: MCP Search Tools (registered in `app/server.py`)

Three tools wired through RefCache:

1. **`search_headlines`** — `@cache.cached(namespace="headlines", ttl=1800)` (30min)
   - Params: country, category, sources, query, page_size
   - Returns: article list with total_results

2. **`search_everything`** — `@cache.cached(namespace="everything", ttl=3600)` (1h)
   - Params: query (required), search_in, sources, domains, from_date, to_date, language, sort_by, page_size
   - Returns: article list with total_results

3. **`list_sources`** — `@cache.cached(namespace="sources", ttl=86400)` (24h)
   - Params: category, language, country
   - Returns: source list

All tools:
- Validate NEWS_API_KEY is set (clear error message if not)
- Use RefCache for large result sets (100 articles → preview + pagination)
- Return `dict[str, Any]` as required by `@cache.cached`

### Task-04: Tests

- **Unit tests** for Pydantic models (validation, serialization, edge cases)
- **Unit tests** for client (mock httpx responses, error paths, auth errors, rate limits)
- **Integration tests** for MCP tools (mock client, verify RefCache wrapping, verify tool registration)
- **Edge cases**: empty results, missing fields in API response, network timeouts

## File Structure After Completion

```
app/tools/newsapi/
├── __init__.py          # Public API exports
├── client.py            # NewsAPIClient (async httpx)
├── models.py            # Pydantic models
└── search.py            # Tool implementation functions (called by server.py)

tests/
├── test_newsapi_models.py
├── test_newsapi_client.py
└── test_newsapi_tools.py
```

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| NewsAPI free tier hits 100 req/day fast | High | High | Aggressive caching (30min–24h TTLs), mock in tests |
| API response schema changes | Medium | Low | Pydantic validation catches; extra="ignore" on models |
| Truncated content misleads agents | Medium | High | Clear field description: "first ~200 chars, use get_article_content for full text" |

## Dependencies

- **Upstream**: Goal 01 (release pipeline validated)
- **Downstream**: Goal 03 (extraction uses Article URLs from here), Goal 04 (semantic search indexes articles from here)

## References

- [NewsAPI.org Documentation](https://newsapi.org/docs)
- [NewsAPI.org Endpoints](https://newsapi.org/docs/endpoints)
- [httpx Documentation](https://www.python-httpx.org/)
- [yt-mcp client.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/client.py) — reference pattern
- [yt-mcp models.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/models.py) — reference pattern