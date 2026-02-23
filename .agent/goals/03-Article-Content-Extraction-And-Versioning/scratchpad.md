# Goal 03: Article Content Extraction & Versioning

> **Status**: ⚪ Not Started
> **Priority**: High
> **Created**: 2026-02-23
> **Updated**: 2026-02-23

## Overview

NewsAPI.org only returns truncated content (~200 chars). This goal builds a full-text extraction pipeline using trafilatura, introduces a version-aware data model (same article URL can have multiple snapshots over time), and provides MCP tools for agents to fetch and inspect article content with version history.

This is the critical data-enrichment layer that transforms shallow API results into rich, searchable content for Goal 04 (ChromaDB) and persistable records for Goal 05 (Supabase).

## Success Criteria

- [ ] `app/tools/newsapi/extractor.py` — trafilatura-based full-text extraction from URLs
- [ ] `app/tools/newsapi/models.py` extended with `ArticleVersion`, `ArticleWithVersions`, `ExtractionResult`
- [ ] Content hashing (SHA-256) for deduplication — same hash = no new version created
- [ ] `get_article_content` MCP tool — extracts full text, creates version if content changed
- [ ] `get_article_versions` MCP tool — lists all versions of an article by URL
- [ ] In-memory version store as first implementation (Supabase backing in Goal 05)
- [ ] Version metadata: version_number, content_hash, fetched_at, title diff detection
- [ ] Tests: extraction (mocked HTTP), hashing, version creation/dedup logic
- [ ] ≥73% coverage maintained

## Context & Background

### Why Versioning?

News articles change after publication:
- **Corrections** — factual errors fixed, sometimes silently
- **Updates** — developing stories get new paragraphs
- **Headline changes** — A/B testing or editorial revisions
- **Paywall changes** — content may become restricted over time
- **Retractions** — content removed entirely

For an agentic system, tracking these changes is valuable:
- Agent can compare versions to detect corrections
- Semantic search can find content that was later removed
- Supabase provides a permanent audit trail

### Why trafilatura?

| Library | Pros | Cons |
|---------|------|------|
| trafilatura | Best extraction quality, active maintenance, handles diverse sites | Slower than simple parsers |
| newspaper3k | Popular, fast | Abandoned (last release 2020), Python 3.12 issues |
| readability-lxml | Fast, simple | Less accurate on complex layouts |
| goose3 | Good for news | Less maintained than trafilatura |

trafilatura is the clear winner for news article extraction — it's purpose-built for it.

### Data Model Design

```
Article (identity — one per URL)
  ├── url (canonical identifier, UNIQUE)
  ├── source_id (FK to Source from NewsAPI)
  ├── first_seen_at
  ├── latest_version_number
  │
  └── ArticleVersion[] (one per fetch where content changed)
       ├── version_number (1, 2, 3, ...)
       ├── title
       ├── description
       ├── content (full extracted text)
       ├── content_hash (SHA-256 of content)
       ├── url_to_image
       ├── fetched_at
       └── metadata (JSONB — extra fields, extraction stats)
```

Key principle: **URL is the canonical identifier**. Two different API results with the same URL are the same article. Content hash determines whether a new version is needed.

## Constraints & Requirements

- **Hard**: Extraction must be async-compatible (trafilatura is sync — run in executor)
- **Hard**: Content hash computed on normalized text (strip whitespace, lowercase) for stable dedup
- **Hard**: Version store must be pluggable — in-memory now, Supabase later (Goal 05)
- **Hard**: `get_article_content` must return `dict[str, Any]` per RefCache rules
- **Soft**: Extraction timeout of 15 seconds per URL (some sites are slow)
- **Soft**: Cache extracted content permanently in RefCache (content at a point in time doesn't change)
- **Out of Scope**: Supabase persistence (Goal 05), ChromaDB indexing (Goal 04)

## Tasks

| Task ID | Description | Status | Depends On |
|---------|-------------|--------|------------|
| Task-01 | Version-aware Pydantic models | ⚪ Not Started | Goal 02 Task-01 |
| Task-02 | trafilatura extraction module | ⚪ Not Started | — |
| Task-03 | In-memory article version store | ⚪ Not Started | Task-01 |
| Task-04 | MCP tools: get_article_content, get_article_versions | ⚪ Not Started | Task-02, Task-03 |
| Task-05 | Tests for extraction, hashing, versioning | ⚪ Not Started | Task-04 |

## Task Details

### Task-01: Version-Aware Pydantic Models

Extend `app/tools/newsapi/models.py` with:

- `ExtractionResult` — extracted content + metadata from trafilatura
  - `content`: full text
  - `title`: extracted title (may differ from API title)
  - `author`: extracted author
  - `date`: extracted publication date
  - `content_hash`: SHA-256 of normalized content
  - `extraction_method`: which extractor succeeded
  - `word_count`: for quick size assessment
  - `language`: detected language

- `ArticleVersion` — a single snapshot of an article
  - `version_number`: int (1-indexed)
  - `title`: str
  - `description`: str | None
  - `content`: str (full text)
  - `content_hash`: str (SHA-256)
  - `url_to_image`: str | None
  - `fetched_at`: datetime
  - `word_count`: int
  - `metadata`: dict[str, Any] (extraction stats, API fields, etc.)

- `ArticleWithVersions` — the canonical article identity + all versions
  - `url`: str (canonical identifier)
  - `source_id`: str | None
  - `source_name`: str | None
  - `author`: str | None
  - `first_seen_at`: datetime
  - `latest_version_number`: int
  - `versions`: list[ArticleVersion]

### Task-02: Trafilatura Extraction Module (`app/tools/newsapi/extractor.py`)

```
class ArticleExtractor:
    async def extract(self, url: str, timeout_seconds: float = 15.0) -> ExtractionResult
    def _normalize_content(self, text: str) -> str
    def _compute_content_hash(self, normalized_text: str) -> str
```

Key implementation details:
- `trafilatura.fetch_url()` + `trafilatura.extract()` are sync — wrap in `asyncio.to_thread()`
- Normalize content before hashing: strip whitespace, collapse newlines, lowercase
- Return rich metadata from trafilatura: comments, tables, links extraction
- Handle failures gracefully: site down, paywall, JS-only rendering → clear error in result
- Accept optional `httpx.AsyncClient` for sites where trafilatura fails (fallback)

### Task-03: In-Memory Article Version Store (`app/tools/newsapi/version_store.py`)

```
class ArticleVersionStore(Protocol):
    """Protocol for article version storage — in-memory now, Supabase later."""

    async def get_article(self, url: str) -> ArticleWithVersions | None
    async def upsert_article(self, url: str, version: ArticleVersion, source_id: str | None, source_name: str | None, author: str | None) -> tuple[ArticleWithVersions, bool]
    # Returns (article, is_new_version)

    async def list_articles(self, source_id: str | None = None, limit: int = 100) -> list[ArticleWithVersions]

class InMemoryVersionStore:
    """Dict-backed store for development. Replaced by Supabase in Goal 05."""
    ...
```

The `upsert_article` flow:
1. Look up article by URL
2. If not found → create article + version 1
3. If found → compare content_hash with latest version
4. If hash differs → append new version (version_number = latest + 1)
5. If hash matches → no-op (return existing, is_new_version=False)

### Task-04: MCP Tools

**`get_article_content`** — `@cache.cached(namespace="articles", ttl=None)` (permanent)
- Params: `url` (required), `force_refresh: bool = False`
- Flow: extract → hash → upsert version → return content + version info
- Returns: article content, version number, whether new version was created
- If `force_refresh`: re-extract even if cached, check for new version

**`get_article_versions`** — no cache (always fresh from store)
- Params: `url` (required)
- Returns: all versions with metadata, diff summary between versions
- Useful for agents investigating article changes over time

### Task-05: Tests

- **Extraction tests**: mock trafilatura responses, timeout handling, failure modes
- **Hashing tests**: normalization consistency, different content → different hash, same content → same hash
- **Version store tests**: create, dedup, multiple versions, list by source
- **Tool integration tests**: mock extractor + store, verify RefCache wrapping

## Version Store Interface Design

The `Protocol` approach allows us to swap implementations:

```
Phase 1 (this goal):  InMemoryVersionStore  — fast, ephemeral, good for dev
Phase 2 (Goal 05):    SupabaseVersionStore  — persistent, production-ready
```

Both implement the same `ArticleVersionStore` protocol, so all tool code is unchanged when we add Supabase. The server's config determines which store to instantiate.

## File Structure After Completion

```
app/tools/newsapi/
├── __init__.py          # Updated exports
├── client.py            # (from Goal 02)
├── models.py            # Extended with ArticleVersion, ArticleWithVersions, ExtractionResult
├── search.py            # (from Goal 02)
├── extractor.py         # ArticleExtractor (trafilatura wrapper)
└── version_store.py     # ArticleVersionStore protocol + InMemoryVersionStore

tests/
├── test_newsapi_models.py    # (extended)
├── test_newsapi_client.py    # (from Goal 02)
├── test_newsapi_tools.py     # (extended)
├── test_extractor.py         # NEW
└── test_version_store.py     # NEW
```

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| trafilatura fails on many news sites (JS-rendered, paywalled) | High | Medium | Fallback to raw httpx + BeautifulSoup; report extraction quality in metadata |
| Content normalization isn't stable (different runs → different hashes) | High | Low | Thorough normalization: strip HTML entities, normalize unicode, collapse whitespace |
| In-memory store loses data on restart | Medium | Certain | Acceptable for dev; Goal 05 adds Supabase persistence; RefCache also caches results |
| trafilatura sync blocking the event loop | High | Certain | Always use `asyncio.to_thread()` — never call sync trafilatura directly |

## Dependencies

- **Upstream**: Goal 02 (needs Article model and NewsAPI client for source metadata)
- **Downstream**: Goal 04 (ChromaDB indexes extracted content), Goal 05 (Supabase persists versions)

## Open Questions

- [ ] Should we store the raw HTML as well as extracted text? (storage cost vs. re-extraction capability)
- [ ] Should version diffs be computed eagerly (on create) or lazily (on request)?
- [ ] How aggressive should content normalization be? (e.g., strip all formatting vs. preserve paragraphs)

## References

- [trafilatura documentation](https://trafilatura.readthedocs.io/)
- [trafilatura Python API](https://trafilatura.readthedocs.io/en/latest/corefunctions.html)
- [yt-mcp comment_chunker.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/semantic/comment_chunker.py) — reference for content → Document conversion
- [SHA-256 hashing in Python](https://docs.python.org/3/library/hashlib.html)