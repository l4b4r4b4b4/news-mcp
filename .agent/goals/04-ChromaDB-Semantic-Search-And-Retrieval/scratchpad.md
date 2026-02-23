# Goal 04: ChromaDB Semantic Search & Retrieval

> **Status**: ⚪ Not Started
> **Priority**: High
> **Created**: 2026-02-23
> **Updated**: 2026-02-23

## Overview

Build the local retrieval database layer using ChromaDB in **server mode** (thin client → Docker service), following the auto-index-on-search pattern from yt-mcp's comment retrieval tools. When an agent searches for articles semantically, any un-indexed articles in scope are automatically extracted, chunked, embedded, and indexed before the search executes — making the retrieval database grow organically through normal agent usage.

The key architectural difference from yt-mcp: we use ChromaDB's `HttpClient` (thin client) pointing at a Chroma server running in Docker, rather than embedded Chroma with `persist_directory`. This is production-ready, supports multiple concurrent MCP server instances, and separates compute from storage.

Article **versioning** is a first-class concern: each version of an article gets its own chunks in the vector store with version metadata, so agents can search across the full history of content changes.

## Success Criteria

- [ ] ChromaDB server added to `docker-compose.yml` as a service
- [ ] `app/tools/newsapi/semantic/config.py` — settings for Chroma server URL, embeddings, chunking
- [ ] `app/tools/newsapi/semantic/store.py` — `chromadb.HttpClient` factory (thin client)
- [ ] `app/tools/newsapi/semantic/chunker.py` — article text → LangChain Documents with version metadata
- [ ] `app/tools/newsapi/semantic/indexer.py` — `ArticleIndexer` with version-aware indexing
- [ ] `app/tools/newsapi/semantic/tools.py` — MCP tool implementations
- [ ] `semantic_search_articles` MCP tool — auto-indexes missing articles on the fly
- [ ] `index_source_articles` MCP tool — bulk-index recent articles from a source
- [ ] `get_indexed_articles` MCP tool — list what's in the vector DB
- [ ] `delete_indexed_article` MCP tool — remove an article from the index
- [ ] `warmup_semantic_search` MCP tool — pre-load embedding model
- [ ] Version-aware indexing: new versions of articles get re-indexed alongside old versions
- [ ] Metadata filtering works: by source_id, article URL, version_number, date range
- [ ] Tests with mocked Chroma client (no Docker dependency for unit tests)
- [ ] ≥73% coverage maintained

## Context & Background

### Thin Client vs. Embedded Chroma

| Aspect | yt-mcp (Embedded) | news-mcp (Server Mode) |
|--------|-------------------|----------------------|
| Client | `Chroma(persist_directory=...)` | `chromadb.HttpClient(host=..., port=...)` |
| Process | In-process, same PID | Separate Docker container |
| Concurrency | Single writer | Multiple concurrent clients |
| Persistence | Local filesystem | Server-managed (Docker volume) |
| Production readiness | Dev/single-user | Multi-instance ready |
| Operational complexity | None | Requires Docker |
| LangChain wrapper | `langchain-chroma` with `Chroma(...)` | `langchain-chroma` with `Chroma(client=http_client)` |

### Auto-Index-on-Search Pattern (from yt-mcp)

The pattern from `yt-mcp/app/tools/youtube/semantic/tools.py::semantic_search_comments`:

1. Agent calls `semantic_search_articles(query="climate policy", source_ids=["bbc-news"])`
2. Tool determines scope — all articles from BBC News
3. Checks which articles are already indexed in Chroma
4. For un-indexed articles: fetch content (via Goal 03 extraction) → chunk → embed → insert
5. Execute similarity search over the now-complete index
6. Return ranked results with metadata

This makes the retrieval database **self-building** — no separate ingestion step needed.

### Version-Aware Vector Store Design

Each chunk in Chroma gets metadata:

```
{
    "article_url": "https://bbc.co.uk/news/12345",
    "source_id": "bbc-news",
    "source_name": "BBC News",
    "article_title": "Climate Policy Update",
    "version_number": 2,
    "content_hash": "sha256:abc123...",
    "fetched_at": "2026-02-23T10:30:00Z",
    "published_at": "2026-02-22T08:00:00Z",
    "chunk_index": 3,
    "total_chunks": 7,
    "content_type": "article",
    "is_latest_version": true
}
```

When a new version is indexed:
1. Old version chunks get `is_latest_version: false` (metadata update)
2. New version chunks are inserted with `is_latest_version: true`
3. Default search filters to `is_latest_version: true` (but can be overridden)
4. Agent can explicitly search across all versions for change-tracking use cases

### Collection Strategy

Single collection `news_articles` with `content_type` metadata for filtering:
- `content_type: "article"` — full article text chunks
- Future: `content_type: "headline"` — headline-only for quick semantic matching

Alternative considered: separate collections per source. Rejected because:
- Cross-source search is a primary use case
- Chroma's metadata filtering handles source scoping well
- Fewer collections = simpler management

## Constraints & Requirements

- **Hard**: ChromaDB accessed via `HttpClient` (thin client), NOT embedded mode
- **Hard**: Docker service required — document clearly in README and docker-compose.yml
- **Hard**: Chunker must include version metadata on every chunk
- **Hard**: Auto-indexing must not block the search if extraction fails for some articles (partial results OK)
- **Hard**: All MCP tools return `dict[str, Any]` per RefCache rules
- **Soft**: Default search filters to latest version only
- **Soft**: Chunk size ~256 tokens with ~50 token overlap (same as yt-mcp defaults)
- **Soft**: Nomic embeddings for consistency with yt-mcp ecosystem
- **Out of Scope**: Supabase sync of indexing state (Goal 05)

## Tasks

| Task ID | Description | Status | Depends On |
|---------|-------------|--------|------------|
| Task-01 | docker-compose ChromaDB service + semantic config | ⚪ Not Started | Goal 01 |
| Task-02 | Chroma thin client store factory | ⚪ Not Started | Task-01 |
| Task-03 | Article chunker with version metadata | ⚪ Not Started | Goal 03 Task-01 |
| Task-04 | ArticleIndexer with version-aware indexing | ⚪ Not Started | Task-02, Task-03 |
| Task-05 | MCP semantic search tools (auto-index pattern) | ⚪ Not Started | Task-04 |
| Task-06 | Tests for chunker, indexer, tools | ⚪ Not Started | Task-05 |

## Task Details

### Task-01: Docker-Compose & Semantic Config

**`docker-compose.yml`** — add ChromaDB service:

```yaml
services:
  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8100:8000"
    volumes:
      - chroma_data:/chroma/chroma
    environment:
      - ANONYMIZED_TELEMETRY=FALSE
      - IS_PERSISTENT=TRUE
    restart: unless-stopped

volumes:
  chroma_data:
```

**`app/tools/newsapi/semantic/config.py`** — SemanticSearchConfig:

- `chroma_host`: str (default: "localhost")
- `chroma_port`: int (default: 8100)
- `chroma_collection_name`: str (default: "news_articles")
- `embedding_model`: str (default: "nomic-embed-text-v1.5")
- `embedding_dimensionality`: int (default: 512) — Matryoshka
- `embedding_inference_mode`: "local" | "remote" | "dynamic"
- `chunk_size`: int (default: 256 tokens)
- `chunk_overlap`: int (default: 50 tokens)
- `tokenizer_model`: str (default: "cl100k_base")
- HNSW parameters: space, max_neighbors, ef_construction, ef_search
- Env prefix: `SEMANTIC_`

### Task-02: Thin Client Store Factory (`store.py`)

```python
import chromadb
from langchain_chroma import Chroma

def create_vector_store(config: SemanticSearchConfig, embeddings=None) -> Chroma:
    http_client = chromadb.HttpClient(
        host=config.chroma_host,
        port=config.chroma_port,
    )
    return Chroma(
        client=http_client,
        collection_name=config.chroma_collection_name,
        embedding_function=embeddings or create_embeddings(config),
    )
```

Key difference from yt-mcp: `client=http_client` instead of `persist_directory=...`.

### Task-03: Article Chunker (`chunker.py`)

Converts extracted article content into LangChain `Document` objects:

```python
class ArticleChunker:
    def __init__(self, config: SemanticSearchConfig):
        self.text_splitter = TokenTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )

    def chunk_article(
        self,
        article: ArticleWithVersions,
        version_number: int | None = None,  # None = latest
    ) -> list[Document]:
        """Chunk a specific version of an article into Documents."""
        ...
```

Each Document's metadata includes:
- `article_url`, `source_id`, `source_name`, `article_title`
- `version_number`, `content_hash`, `fetched_at`, `published_at`
- `chunk_index`, `total_chunks`
- `content_type: "article"`
- `is_latest_version: bool`
- `word_count` (of the full article, for context)

### Task-04: ArticleIndexer (`indexer.py`)

```python
class ArticleIndexer:
    def __init__(self, vector_store: Chroma, chunker: ArticleChunker):
        ...

    async def index_article(
        self,
        article: ArticleWithVersions,
        version_number: int | None = None,
        force_reindex: bool = False,
    ) -> IndexingResult:
        """Index a specific version. Handles is_latest_version updates."""
        ...

    def is_article_indexed(self, article_url: str, version_number: int | None = None) -> bool:
        """Check if article (optionally specific version) is in the index."""
        ...

    async def delete_article(self, article_url: str, version_number: int | None = None) -> int:
        """Delete chunks. None version = all versions."""
        ...

    async def get_indexed_article_urls(self) -> list[dict]:
        """List all indexed articles with version info."""
        ...

    async def update_latest_version_flags(self, article_url: str, new_latest: int) -> None:
        """Mark old versions as not-latest when new version indexed."""
        ...
```

Version-aware indexing flow:
1. Check if this version is already indexed → skip if so (unless force_reindex)
2. If indexing a newer version than what exists:
   a. Update existing chunks: `is_latest_version = false`
   b. Chunk the new version
   c. Insert new chunks with `is_latest_version = true`
3. If indexing an older version (backfill): insert with `is_latest_version = false`

### Task-05: MCP Semantic Search Tools (`tools.py`)

**`warmup_semantic_search`** — Pre-load embedding model
- Same pattern as yt-mcp: downloads ~270MB model on first run
- No caching needed (idempotent)

**`semantic_search_articles`** — Primary search tool
- Params: `query`, `source_ids: list[str] | None`, `domains: list[str] | None`, `k: int = 10`, `include_all_versions: bool = False`, `min_score: float | None = None`
- Auto-index flow:
  1. Determine scope (source_ids → fetch recent articles from NewsAPI)
  2. Check which articles are indexed
  3. For un-indexed: extract content (Goal 03) → chunk → embed → insert
  4. Search with metadata filters (source_id, is_latest_version)
  5. Return ranked results with article metadata and chunk text
- Returns indexing_stats (checked, indexed, already_indexed, failed)

**`index_source_articles`** — Bulk pre-indexing
- Params: `source_id`, `max_articles: int = 50`, `force_reindex: bool = False`
- Fetches recent articles from source via `search_everything`
- Extracts + indexes each one
- Returns progress stats

**`get_indexed_articles`** — Inspection tool
- Returns list of indexed articles with: URL, title, source, version count, chunk count, last indexed

**`delete_indexed_article`** — Cleanup tool
- Params: `article_url`, `version_number: int | None = None`
- None version = delete all versions
- Returns count of chunks deleted

### Task-06: Tests

- **Chunker tests**: article → documents, metadata correctness, version tagging, empty content handling
- **Indexer tests**: mock Chroma client, index/dedup/delete flow, version flag updates
- **Tool tests**: mock indexer + client, auto-index flow, search result formatting
- **Config tests**: env var loading, defaults, validation
- **Store tests**: HttpClient creation, connection error handling

## File Structure After Completion

```
app/tools/newsapi/semantic/
├── __init__.py              # Public API exports
├── config.py                # SemanticSearchConfig (Chroma server, embeddings, chunking)
├── store.py                 # ChromaDB HttpClient factory + LangChain Chroma wrapper
├── embeddings.py            # Nomic embedding factory (same pattern as yt-mcp)
├── chunker.py               # ArticleChunker (article text → Documents with version metadata)
├── indexer.py               # ArticleIndexer (version-aware index/dedup/delete)
├── tokenizers.py            # Tiktoken/HuggingFace tokenizer factory (same as yt-mcp)
└── tools.py                 # MCP tool implementations (search, index, manage)

tests/
├── test_semantic_config.py
├── test_article_chunker.py
├── test_article_indexer.py
└── test_semantic_tools.py
```

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| ChromaDB server not running → all semantic tools fail | High | Medium | Clear error message: "ChromaDB server not reachable at {host}:{port}. Run: docker compose up chromadb". Health check tool reports Chroma status. |
| Auto-indexing is slow for large scopes (50+ articles) | Medium | High | Progress reporting in tool response; recommend `index_source_articles` for bulk pre-indexing; set reasonable `max_articles` defaults |
| Embedding model download blocks first search (~270MB) | Medium | Certain | `warmup_semantic_search` tool + clear instructions in server instructions |
| Chroma metadata update for `is_latest_version` is not atomic | Low | Medium | Acceptable for this use case — worst case, a brief window where old+new are both "latest". Search results are still valid. |
| Version metadata makes chunks heavier → more memory | Low | Low | Metadata is small (strings + ints). Chunked text dominates memory. |
| `langchain-chroma` doesn't support `client=` kwarg in newer versions | Medium | Low | Pin `langchain-chroma>=1.1.0` which supports it; test on upgrade |

## Dependencies

- **Upstream**: Goal 02 (search tools provide article discovery), Goal 03 (extraction + versioning provides content to index)
- **Downstream**: Goal 05 (Supabase can sync indexing tracking state from Chroma)
- **External**: Docker (for ChromaDB server), Nomic embeddings model (~270MB download)

## Open Questions

- [ ] Should we support a fallback to embedded Chroma when Docker isn't available? (dev convenience vs. complexity)
- [ ] Should `semantic_search_articles` trigger article extraction inline, or require articles to already have content from Goal 03?
  - Leaning toward: trigger extraction inline (true auto-index-on-search, seamless agent experience)
- [ ] Collection-level HNSW config: should we expose this to agents or keep it internal?
  - Leaning toward: internal only, agents don't need to tune HNSW parameters
- [ ] Should we track indexing state in Chroma metadata alone, or maintain a separate tracking table?
  - Leaning toward: Chroma metadata is sufficient for now; Goal 05 adds Supabase tracking table for production

## References

- [ChromaDB Python Client docs](https://docs.trychroma.com/docs/languages/python)
- [ChromaDB Docker deployment](https://docs.trychroma.com/production/containers/docker)
- [langchain-chroma with HttpClient](https://python.langchain.com/docs/integrations/vectorstores/chroma/)
- [yt-mcp semantic/store.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/semantic/store.py) — reference for vector store factory
- [yt-mcp semantic/indexer.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/semantic/indexer.py) — reference for indexing pattern
- [yt-mcp semantic/tools.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/semantic/tools.py) — reference for auto-index-on-search pattern
- [yt-mcp semantic/comment_chunker.py](../../../../../../mcp-refcache/examples/yt-mcp/app/tools/youtube/semantic/comment_chunker.py) — reference for chunking with metadata
- [Nomic Embed Text v1.5](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) — embedding model docs