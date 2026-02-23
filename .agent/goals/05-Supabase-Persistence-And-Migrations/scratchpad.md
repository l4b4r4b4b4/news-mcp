# Goal 05: Supabase Persistence & Migrations

> **Status**: ⚪ Not Started
> **Priority**: Medium
> **Created**: 2026-02-23
> **Updated**: 2026-02-23

## Overview

Create the Supabase persistence layer and reference SQL migration files for the news-mcp data model. This goal bridges the ephemeral in-memory version store (Goal 03) and local ChromaDB index (Goal 04) with a durable, queryable Postgres backend via Supabase. The migrations define the canonical schema that all MCP app instances share, and the `SupabaseVersionStore` implements the `ArticleVersionStore` protocol so it's a drop-in replacement for `InMemoryVersionStore`.

This goal also introduces an `article_embeddings_tracking` table that records which article versions have been indexed into ChromaDB — enabling cross-instance consistency and re-indexing after Chroma data loss.

## Success Criteria

- [ ] `migrations/` directory with numbered SQL migration files (Supabase-compatible)
- [ ] `00001_create_sources.sql` — news source registry
- [ ] `00002_create_articles.sql` — canonical article identity (deduplicated by URL)
- [ ] `00003_create_article_versions.sql` — versioned content snapshots with content_hash
- [ ] `00004_create_article_embeddings_tracking.sql` — which versions are indexed in Chroma
- [ ] `00005_create_indexes_and_rls.sql` — performance indexes + Row Level Security policies
- [ ] `app/tools/newsapi/supabase_store.py` — `SupabaseVersionStore` implementing `ArticleVersionStore` protocol
- [ ] Config: `SUPABASE_URL` and `SUPABASE_KEY` in `app/config.py` (optional — server works without Supabase)
- [ ] Server auto-selects store: Supabase if configured, in-memory fallback otherwise
- [ ] Embeddings tracking: sync Chroma indexing state to Supabase after each index operation
- [ ] Tests: store protocol compliance, migration SQL validity, upsert/dedup logic
- [ ] ≥73% coverage maintained

## Context & Background

### Why Supabase?

- **Hosted Postgres** — no infrastructure to manage
- **REST API + Python client** — `supabase-py` wraps PostgREST
- **Row Level Security** — multi-tenant ready from day one
- **Realtime subscriptions** — future: agents get notified of new articles
- **Auth integration** — future: per-user article collections
- **Free tier** — 500MB database, 50K monthly active users

### Relationship Between Storage Layers

```
┌─────────────────────────────────────────────────────────┐
│                    MCP Server Runtime                    │
│                                                         │
│  ArticleVersionStore (Protocol)                         │
│  ┌─────────────────────┐  ┌──────────────────────────┐  │
│  │ InMemoryVersionStore│  │ SupabaseVersionStore     │  │
│  │ (dev / no Supabase) │  │ (production / configured)│  │
│  └────────┬────────────┘  └────────────┬─────────────┘  │
│           │ same interface              │                │
│           ▼                             ▼                │
│  dict[str, ArticleWithVersions]    Supabase Postgres    │
│  (ephemeral, in-process)           (durable, shared)    │
│                                         │                │
│  ChromaDB (semantic search)             │                │
│  ┌──────────────────────┐               │                │
│  │ news_articles        │◄──── sync ────┘                │
│  │ (vector embeddings)  │  article_embeddings_tracking   │
│  └──────────────────────┘                                │
└─────────────────────────────────────────────────────────┘
```

- **Supabase** is the source of truth for article identity and version history
- **ChromaDB** is the semantic search index (derived data, can be rebuilt from Supabase)
- **article_embeddings_tracking** in Supabase records what's indexed in Chroma, enabling:
  - Re-indexing after Chroma data loss
  - Cross-instance consistency (multiple MCP servers share same Supabase)
  - Audit trail of indexing operations

### Migration File Conventions

Following Supabase CLI migration conventions:
- Files in `migrations/` directory (not `supabase/migrations/` — we're not using Supabase CLI directly)
- Numbered sequentially: `00001_`, `00002_`, etc.
- Pure SQL, idempotent where possible (`CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`)
- Each migration is a single transaction
- Reference files — users apply via Supabase dashboard SQL editor, `psql`, or Supabase CLI

## Constraints & Requirements

- **Hard**: Supabase is **optional at runtime** — server must work without it (in-memory fallback)
- **Hard**: `SupabaseVersionStore` must implement `ArticleVersionStore` protocol exactly (Goal 03)
- **Hard**: Migrations must be idempotent (safe to re-run)
- **Hard**: URL is the canonical article identifier (UNIQUE constraint)
- **Hard**: `content_hash` used for version deduplication (same hash = no new version)
- **Hard**: No secrets in migration files — use Supabase environment variables
- **Soft**: RLS policies for future multi-tenant support
- **Soft**: Timestamps use `timestamptz` (timezone-aware)
- **Soft**: JSONB for extensible metadata fields
- **Out of Scope**: Supabase Auth integration, Realtime subscriptions, Edge Functions

## Tasks

| Task ID | Description | Status | Depends On |
|---------|-------------|--------|------------|
| Task-01 | SQL migration files (5 files) | ⚪ Not Started | Goal 03 Task-01 (models) |
| Task-02 | Supabase config in app/config.py | ⚪ Not Started | Goal 01 |
| Task-03 | SupabaseVersionStore implementation | ⚪ Not Started | Task-01, Task-02, Goal 03 Task-03 |
| Task-04 | Embeddings tracking sync layer | ⚪ Not Started | Task-03, Goal 04 Task-04 |
| Task-05 | Auto-select store based on config | ⚪ Not Started | Task-03 |
| Task-06 | Tests for store, tracking, and migration SQL | ⚪ Not Started | Task-05 |

## Task Details

### Task-01: SQL Migration Files

**`migrations/00001_create_sources.sql`**

```sql
-- News source registry (populated from NewsAPI /sources endpoint)
CREATE TABLE IF NOT EXISTS sources (
    id              TEXT PRIMARY KEY,           -- NewsAPI source ID e.g. "bbc-news"
    name            TEXT NOT NULL,
    description     TEXT,
    url             TEXT,
    category        TEXT,                       -- business, entertainment, general, health, science, sports, technology
    language        TEXT,                       -- ISO 639-1 e.g. "en"
    country         TEXT,                       -- ISO 3166-1 alpha-2 e.g. "us"
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**`migrations/00002_create_articles.sql`**

```sql
-- Canonical article identity (one row per unique URL)
CREATE TABLE IF NOT EXISTS articles (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    url                     TEXT NOT NULL UNIQUE,        -- canonical identifier
    source_id               TEXT REFERENCES sources(id) ON DELETE SET NULL,
    source_name             TEXT,                        -- denormalized for convenience
    author                  TEXT,
    published_at            TIMESTAMPTZ,
    first_seen_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    latest_version_number   INT NOT NULL DEFAULT 1,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**`migrations/00003_create_article_versions.sql`**

```sql
-- Versioned content snapshots — each fetch where content changed creates a new row
CREATE TABLE IF NOT EXISTS article_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id          UUID NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
    version_number      INT NOT NULL,
    title               TEXT NOT NULL,
    description         TEXT,
    content             TEXT,                       -- full extracted text (trafilatura)
    content_hash        TEXT NOT NULL,              -- SHA-256 of normalized content
    url_to_image        TEXT,
    word_count          INT NOT NULL DEFAULT 0,
    fetched_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    metadata            JSONB NOT NULL DEFAULT '{}', -- extraction stats, API fields, etc.
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(article_id, version_number)
);
```

**`migrations/00004_create_article_embeddings_tracking.sql`**

```sql
-- Tracks which article versions have been indexed into ChromaDB
-- Enables re-indexing after Chroma data loss and cross-instance consistency
CREATE TABLE IF NOT EXISTS article_embeddings_tracking (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id          UUID NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
    version_number      INT NOT NULL,
    chroma_collection   TEXT NOT NULL,               -- e.g. "news_articles"
    chunk_count         INT NOT NULL DEFAULT 0,
    chroma_host         TEXT,                        -- which Chroma server was used
    indexed_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(article_id, version_number, chroma_collection)
);
```

**`migrations/00005_create_indexes_and_rls.sql`**

```sql
-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_articles_source_id ON articles(source_id);
CREATE INDEX IF NOT EXISTS idx_articles_published_at ON articles(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url);
CREATE INDEX IF NOT EXISTS idx_article_versions_article_id ON article_versions(article_id);
CREATE INDEX IF NOT EXISTS idx_article_versions_content_hash ON article_versions(content_hash);
CREATE INDEX IF NOT EXISTS idx_article_versions_fetched_at ON article_versions(fetched_at DESC);
CREATE INDEX IF NOT EXISTS idx_embeddings_tracking_article_id ON article_embeddings_tracking(article_id);

-- Updated-at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_sources_updated_at
    BEFORE UPDATE ON sources
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_articles_updated_at
    BEFORE UPDATE ON articles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Row Level Security (enable but don't restrict yet — future multi-tenant)
ALTER TABLE sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE articles ENABLE ROW LEVEL SECURITY;
ALTER TABLE article_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE article_embeddings_tracking ENABLE ROW LEVEL SECURITY;

-- Permissive policies for service role (MCP server uses service key)
CREATE POLICY "Service role full access on sources"
    ON sources FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access on articles"
    ON articles FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access on article_versions"
    ON article_versions FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Service role full access on article_embeddings_tracking"
    ON article_embeddings_tracking FOR ALL USING (true) WITH CHECK (true);
```

### Task-02: Supabase Config in `app/config.py`

Add to existing `Settings` class:

- `supabase_url: str | None = None` — Supabase project URL
- `supabase_key: str | None = None` — Supabase service role key (NOT anon key — we need write access)
- `supabase_enabled` property: `bool(self.supabase_url and self.supabase_key)`

### Task-03: SupabaseVersionStore (`app/tools/newsapi/supabase_store.py`)

```python
class SupabaseVersionStore:
    """Supabase-backed article version store.

    Implements the ArticleVersionStore protocol using Supabase
    (PostgREST) for durable, multi-instance persistence.
    """

    def __init__(self, client: supabase.Client):
        self.client = client

    async def get_article(self, url: str) -> ArticleWithVersions | None:
        # Query articles table by URL, join article_versions
        ...

    async def upsert_article(
        self, url: str, version: ArticleVersion,
        source_id: str | None, source_name: str | None, author: str | None,
    ) -> tuple[ArticleWithVersions, bool]:
        # 1. Upsert into articles (on conflict url)
        # 2. Check content_hash against latest version
        # 3. Insert new version if hash differs
        # 4. Update articles.latest_version_number
        ...

    async def list_articles(
        self, source_id: str | None = None, limit: int = 100,
    ) -> list[ArticleWithVersions]:
        # Query with optional source_id filter, order by updated_at desc
        ...
```

Key implementation details:
- `supabase-py` is sync by default — wrap calls in `asyncio.to_thread()` if needed, or use the async client if available
- Upsert logic must be atomic: use Postgres UPSERT (`ON CONFLICT`) for articles, then conditional insert for versions
- The `content_hash` comparison prevents duplicate versions: SELECT latest version's hash → compare → INSERT only if different
- Handle Supabase API errors gracefully: connection refused, auth errors, constraint violations

### Task-04: Embeddings Tracking Sync Layer

After Goal 04's `ArticleIndexer.index_article()` completes, sync state to Supabase:

```python
class EmbeddingsTracker:
    """Syncs ChromaDB indexing state to Supabase for durability."""

    def __init__(self, supabase_client: supabase.Client | None):
        self.client = supabase_client  # None = tracking disabled

    async def record_indexing(
        self,
        article_id: UUID,
        version_number: int,
        collection_name: str,
        chunk_count: int,
        chroma_host: str,
    ) -> None:
        """Record that a version was indexed into Chroma."""
        ...

    async def get_unindexed_versions(
        self, collection_name: str,
    ) -> list[dict]:
        """Find article versions that exist in Supabase but not in Chroma tracking.
        Used for re-indexing after Chroma data loss."""
        ...

    async def clear_tracking(
        self, article_url: str, version_number: int | None = None,
    ) -> int:
        """Remove tracking records (e.g., when article deleted from Chroma)."""
        ...
```

Integration point: The `ArticleIndexer` (Goal 04) accepts an optional `EmbeddingsTracker`. If provided, it calls `record_indexing()` after successful Chroma insertion. If not provided (no Supabase), indexing still works — tracking is just skipped.

### Task-05: Auto-Select Store Based on Config

In `app/server.py` or a factory module:

```python
def create_version_store(settings: Settings) -> ArticleVersionStore:
    if settings.supabase_enabled:
        from supabase import create_client
        client = create_client(settings.supabase_url, settings.supabase_key)
        return SupabaseVersionStore(client)
    else:
        return InMemoryVersionStore()
```

Log which store is being used at startup for transparency.

### Task-06: Tests

- **Migration SQL tests**: Parse each file, verify valid SQL syntax, check for expected tables/columns/constraints
- **SupabaseVersionStore tests**: Mock `supabase.Client`, test upsert/dedup/list flows, test error handling
- **EmbeddingsTracker tests**: Mock client, test record/query/clear operations
- **Protocol compliance tests**: Verify both `InMemoryVersionStore` and `SupabaseVersionStore` satisfy `ArticleVersionStore` protocol
- **Auto-select tests**: Verify factory picks correct store based on config
- **Integration test** (optional, marked slow): If Supabase credentials available, run actual upsert/query cycle

## File Structure After Completion

```
migrations/
├── 00001_create_sources.sql
├── 00002_create_articles.sql
├── 00003_create_article_versions.sql
├── 00004_create_article_embeddings_tracking.sql
└── 00005_create_indexes_and_rls.sql

app/
├── config.py                               # Extended with supabase_url, supabase_key
├── server.py                               # Uses create_version_store() factory
└── tools/newsapi/
    ├── version_store.py                    # (from Goal 03) Protocol + InMemoryVersionStore
    ├── supabase_store.py                   # NEW: SupabaseVersionStore
    └── embeddings_tracker.py               # NEW: EmbeddingsTracker

tests/
├── test_supabase_store.py                  # NEW
├── test_embeddings_tracker.py              # NEW
├── test_store_factory.py                   # NEW
└── test_migrations.py                      # NEW (SQL parsing/validation)
```

## Data Model Relationships (ERD)

```
┌──────────────┐
│   sources    │
│──────────────│
│ id (PK)      │◄────────────────────────┐
│ name         │                         │
│ description  │                         │
│ url          │                         │
│ category     │                         │
│ language     │                         │
│ country      │                         │
│ created_at   │                         │
│ updated_at   │                         │
└──────────────┘                         │
                                         │
┌──────────────────────────┐             │
│        articles          │             │
│──────────────────────────│             │
│ id (PK, UUID)            │             │
│ url (UNIQUE)             │             │
│ source_id (FK) ──────────┘             │
│ source_name              │
│ author                   │
│ published_at             │
│ first_seen_at            │
│ latest_version_number    │
│ created_at               │
│ updated_at               │
└────────────┬─────────────┘
             │ 1:N
             │
┌────────────▼─────────────────┐    ┌──────────────────────────────────┐
│     article_versions         │    │  article_embeddings_tracking     │
│──────────────────────────────│    │──────────────────────────────────│
│ id (PK, UUID)                │    │ id (PK, UUID)                    │
│ article_id (FK) ─────────────│────│ article_id (FK) ─────────────────│
│ version_number               │    │ version_number                   │
│ title                        │    │ chroma_collection                │
│ description                  │    │ chunk_count                      │
│ content                      │    │ chroma_host                      │
│ content_hash (SHA-256)       │    │ indexed_at                       │
│ url_to_image                 │    └──────────────────────────────────┘
│ word_count                   │
│ fetched_at                   │
│ metadata (JSONB)             │
│ created_at                   │
│ UNIQUE(article_id,           │
│        version_number)       │
└──────────────────────────────┘
```

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Supabase free tier limits (500MB) | Medium | Medium | Article content is text-heavy; monitor usage; consider storing only metadata in Supabase and content in Chroma. 500MB ≈ 50K articles with full text. |
| supabase-py async support is incomplete | Medium | Medium | Use `asyncio.to_thread()` wrapper for sync calls; monitor supabase-py releases for native async |
| Race condition: two instances upsert same article simultaneously | Low | Low | Postgres UNIQUE constraint on `(article_id, version_number)` prevents duplicates; handle IntegrityError gracefully |
| Supabase down → server can't persist | Medium | Low | Graceful degradation: fall back to in-memory store with warning log; queue writes for retry |
| Migration drift between local schema and Supabase | Medium | Medium | Migrations are idempotent (`IF NOT EXISTS`); version-check table could be added later |
| PostgREST query limitations (complex JOINs) | Low | Medium | Use Postgres functions (RPC) for complex queries; keep simple queries via PostgREST |

## Dependencies

- **Upstream**: Goal 03 (ArticleVersionStore protocol + models), Goal 04 (ArticleIndexer for tracking integration)
- **Downstream**: None (this is the final persistence layer)
- **External**: Supabase project (free tier sufficient), supabase-py package (already in deps)

## Open Questions

- [ ] Should we use Supabase's `supabase` CLI for migrations, or keep them as reference SQL files?
  - Leaning toward: reference SQL files (simpler, no CLI dependency, users can apply however they prefer)
- [ ] Should the MCP server create tables on startup if they don't exist (auto-migrate)?
  - Leaning toward: no — migrations are a manual step, server just validates tables exist and logs warnings
- [ ] Should we store full article content in Supabase or just metadata (with content in Chroma)?
  - Leaning toward: full content in Supabase (source of truth) + derived chunks in Chroma (search index)
- [ ] Should `EmbeddingsTracker` be synchronous (block until tracked) or fire-and-forget?
  - Leaning toward: fire-and-forget with retry queue — tracking is secondary to the actual indexing

## References

- [Supabase Python Client](https://supabase.com/docs/reference/python/introduction)
- [Supabase Database Migrations](https://supabase.com/docs/guides/database/migrations)
- [Supabase Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [PostgreSQL UPSERT](https://www.postgresql.org/docs/current/sql-insert.html#SQL-ON-CONFLICT)
- [supabase-py GitHub](https://github.com/supabase/supabase-py)