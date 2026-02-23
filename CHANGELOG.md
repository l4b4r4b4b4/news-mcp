# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned

- **NewsAPI.org search tools** — `search_headlines`, `search_everything`, `list_sources` (Goal 02)
- **Article content extraction** — full-text via trafilatura with version tracking (Goal 03)
- **ChromaDB semantic search** — auto-index-on-search with thin client → server mode (Goal 04)
- **Supabase persistence** — SQL migrations, durable article/version storage (Goal 05)

## [0.0.0] - 2026-02-23

### Added

- Initial scaffolded release from [fastmcp-template](https://github.com/l4b4r4b4b4/fastmcp-template) (standard variant)
- Core server infrastructure with [mcp-refcache](https://github.com/l4b4r4b4b4/mcp-refcache) integration
  - `get_cached_result` — paginate through cached results
  - `health_check` — server health status
  - Admin tools (permission-gated cache inspection)
- Langfuse tracing integration for observability
  - `enable_test_context`, `set_test_context`, `reset_test_context`, `get_trace_info`
- Configuration with pydantic-settings:
  - `NEWS_API_KEY` — NewsAPI.org API key (required for upcoming search tools)
  - `CHROMA_HOST` / `CHROMA_PORT` — ChromaDB server connection (for upcoming semantic search)
  - `SUPABASE_URL` / `SUPABASE_KEY` — optional persistent storage (for upcoming article versioning)
  - Cache backend auto-selection (sqlite for stdio, redis for HTTP modes)
- CLI entry point: `news-mcp stdio | sse | streamable-http`
- Docker support: production, development, and base images
- GitHub Actions CI/CD: lint, test, security scan, PyPI publish, GHCR containers
- 75 tests passing with ≥73% coverage requirement
- Nix flake for reproducible development environment
- Pre-commit hooks (ruff, mypy, bandit)

[Unreleased]: https://github.com/l4b4r4b4b4/news-mcp/compare/v0.0.0...HEAD
[0.0.0]: https://github.com/l4b4r4b4b4/news-mcp/releases/tag/v0.0.0