# News MCP

[![CI](https://github.com/l4b4r4b4b4/news-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/l4b4r4b4b4/news-mcp/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/news-mcp.svg)](https://pypi.org/project/news-mcp/)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Agentic [NewsAPI.org](https://newsapi.org/) tooling for AI agents via the [Model Context Protocol](https://modelcontextprotocol.io/), with semantic search over a self-building ChromaDB retrieval database, article versioning, and optional Supabase persistence.

Built with [FastMCP](https://github.com/jlowin/fastmcp) and [mcp-refcache](https://github.com/l4b4r4b4b4/mcp-refcache).

> **Status: v0.0.0** — Scaffolded release. Core infrastructure works (caching, tracing, CLI, Docker). NewsAPI tools and semantic search are under active development. See [CHANGELOG.md](CHANGELOG.md) for details.

## What This Does

News MCP gives AI agents comprehensive access to news data with intelligent caching and a local retrieval database that grows organically through usage:

1. **Search** — Query NewsAPI.org for headlines, articles, and sources with aggressive caching to respect the 100 req/day free-tier limit.
2. **Extract** — Fetch full article text from URLs using trafilatura (NewsAPI only returns ~200 chars).
3. **Version** — Track article changes over time. Same URL fetched twice with different content creates a new version.
4. **Retrieve** — Semantic search over all indexed articles via ChromaDB. Articles are auto-indexed on first search — no separate ingestion step.
5. **Persist** — Optionally sync everything to Supabase for durable, cross-instance storage.

## Architecture

```
┌───────────────────────────────────────────────────────┐
│                  MCP Clients (Agents)                  │
└─────────────────────────┬─────────────────────────────┘
                          │ MCP Protocol (stdio / streamable-http)
┌─────────────────────────▼─────────────────────────────┐
│               FastMCP Server (server.py)               │
│  ┌──────────────────────────────────────────────────┐  │
│  │  RefCache (preview, pagination, access control)  │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌───────────┐  ┌───────────────┐  ┌────────────────┐ │
│  │  Search   │  │  Extraction & │  │   Semantic     │ │
│  │  Tools    │  │  Versioning   │  │   Search Tools │ │
│  └─────┬─────┘  └───────┬───────┘  └───────┬────────┘ │
│        │                │                   │          │
│  ┌─────▼─────┐  ┌───────▼───────┐  ┌───────▼────────┐ │
│  │  NewsAPI  │  │  trafilatura  │  │   ChromaDB     │ │
│  │  (httpx)  │  │  extractor    │  │  (thin client) │ │
│  └───────────┘  └───────────────┘  └───────┬────────┘ │
│                                            │          │
│  ┌─────────────────────────────────────────▼────────┐ │
│  │            Supabase (optional)                    │ │
│  │  sources │ articles │ article_versions │ tracking │ │
│  └──────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────┘
        ▲                                ▲
        │                                │
  ┌─────┴──────┐                ┌────────┴───────┐
  │ NewsAPI.org │                │ ChromaDB Server│
  │ (external)  │                │ (Docker)       │
  └─────────────┘                └────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) package manager
- A [NewsAPI.org](https://newsapi.org/register) API key (free tier: 100 req/day)
- Docker (for ChromaDB semantic search — optional for basic search tools)

### Installation

```bash
# Clone and install
git clone https://github.com/l4b4r4b4b4/news-mcp
cd news-mcp
uv sync

# Set your API key
export NEWS_API_KEY="your-newsapi-key-here"

# Run the server (stdio mode for Claude Desktop / Zed)
uv run news-mcp stdio

# Or HTTP mode for remote deployment
uv run news-mcp streamable-http --port 8000
```

### Install from PyPI

```bash
# Run directly (no install needed)
NEWS_API_KEY="your-key" uvx news-mcp stdio

# Or install as a tool
uv tool install news-mcp
```

### Start ChromaDB (for Semantic Search)

```bash
# Start the ChromaDB vector database server
docker compose up chromadb -d

# Verify it's running
curl http://localhost:8100/api/v1/heartbeat
```

### Using with Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "news-mcp": {
      "command": "uvx",
      "args": ["news-mcp", "stdio"],
      "env": {
        "NEWS_API_KEY": "your-newsapi-key-here"
      }
    }
  }
}
```

### Using with Zed

The project includes `.zed/settings.json` pre-configured for MCP context servers.

## Tools

### Available Now (v0.0.0)

| Tool | Description |
|------|-------------|
| `get_cached_result` | Retrieve or paginate through cached results |
| `health_check` | Server health status |
| `enable_test_context` | Enable/disable Langfuse test context |
| `set_test_context` | Set test context values for tracing |
| `reset_test_context` | Reset test context to defaults |
| `get_trace_info` | Get current Langfuse tracing status |

### Planned (v0.1.0+)

| Tool | Description | Cache TTL |
|------|-------------|-----------|
| `search_headlines` | Top headlines by country/category/source | 30 min |
| `search_everything` | Full-text article search with date ranges | 1 hour |
| `list_sources` | Available news sources with metadata | 24 hours |
| `get_article_content` | Extract full article text from URL (versioned) | Permanent |
| `get_article_versions` | List all versions of an article by URL | — |
| `semantic_search_articles` | Natural language search (auto-indexes on the fly) | — |
| `index_source_articles` | Bulk-index recent articles from a source | — |
| `get_indexed_articles` | List articles in the vector database | — |
| `delete_indexed_article` | Remove an article from the index | — |
| `warmup_semantic_search` | Pre-load the embedding model | — |

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `NEWS_API_KEY` | Yes (for news tools) | — | NewsAPI.org API key |
| `CHROMA_HOST` | No | `localhost` | ChromaDB server host |
| `CHROMA_PORT` | No | `8100` | ChromaDB server port |
| `SUPABASE_URL` | No | — | Supabase project URL |
| `SUPABASE_KEY` | No | — | Supabase service role key |
| `LANGFUSE_PUBLIC_KEY` | No | — | Langfuse public key for tracing |
| `LANGFUSE_SECRET_KEY` | No | — | Langfuse secret key for tracing |
| `LANGFUSE_HOST` | No | `https://cloud.langfuse.com` | Langfuse host URL |
| `CACHE_BACKEND` | No | `auto` | RefCache backend: `memory`, `sqlite`, `redis`, `auto` |
| `REDIS_URL` | No | `redis://localhost:6379` | Redis URL (when using redis backend) |
| `FASTMCP_PORT` | No | `8000` | Server port for HTTP modes |
| `FASTMCP_HOST` | No | `0.0.0.0` | Server host for HTTP modes |

## Project Structure

```
news-mcp/
├── app/                          # Application code
│   ├── __init__.py               # Version and re-exports
│   ├── __main__.py               # Typer CLI entry point
│   ├── config.py                 # Pydantic settings (env vars)
│   ├── server.py                 # FastMCP server + tool registration
│   ├── tracing.py                # Langfuse TracedRefCache
│   ├── prompts/                  # MCP prompt templates
│   └── tools/                    # Tool modules
│       ├── cache.py              # get_cached_result factory
│       ├── health.py             # health_check factory
│       ├── context.py            # Langfuse test context tools
│       └── newsapi/              # (planned) NewsAPI integration
│           ├── client.py         # Async httpx client
│           ├── models.py         # Pydantic data models
│           ├── search.py         # Search tool implementations
│           ├── extractor.py      # trafilatura article extraction
│           ├── version_store.py  # Article version storage protocol
│           └── semantic/         # ChromaDB semantic search
├── migrations/                   # (planned) Supabase SQL migrations
├── tests/                        # Test suite (75 tests, ≥73% coverage)
├── docker/                       # Dockerfile variants
├── .github/workflows/            # CI/CD pipelines
├── .agent/goals/                 # Development goal tracking
├── pyproject.toml                # Project configuration (uv)
├── docker-compose.yml            # Local dev: news-mcp + ChromaDB
└── flake.nix                     # Nix dev shell
```

## Development

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest

# Lint and format
ruff check . --fix --unsafe-fixes && ruff format .

# Type check
uv run mypy app/

# Run the server locally
uv run news-mcp stdio
```

### Docker

```bash
# Production
docker compose up

# Development (hot reload)
docker compose --profile dev up

# ChromaDB only (for local development)
docker compose up chromadb -d
```

## Roadmap

Development is tracked in `.agent/goals/`:

- [x] **Goal 01** — Initial setup & v0.0.0 release
- [ ] **Goal 02** — NewsAPI client & search tools (httpx, Pydantic models, RefCache)
- [ ] **Goal 03** — Article content extraction & versioning (trafilatura, content hashing)
- [ ] **Goal 04** — ChromaDB semantic search & retrieval (thin client, auto-index-on-search)
- [ ] **Goal 05** — Supabase persistence & migrations (SQL schema, durable storage)

## License

MIT License — see [LICENSE](LICENSE) for details.

## Related Projects

- [mcp-refcache](https://github.com/l4b4r4b4b4/mcp-refcache) — Reference-based caching for MCP servers
- [FastMCP](https://github.com/jlowin/fastmcp) — High-performance MCP server framework
- [Model Context Protocol](https://modelcontextprotocol.io/) — Protocol specification
- [NewsAPI.org](https://newsapi.org/) — News data API