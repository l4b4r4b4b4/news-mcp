# Goal 01: Initial Setup & Release v0.0.0

> **Status**: 🟡 In Progress
> **Priority**: Critical
> **Created**: 2026-02-23
> **Updated**: 2026-02-23
> **PR**: [#1](https://github.com/l4b4r4b4b4/news-mcp/pull/1)

## Overview

Validate the scaffolded project works correctly, clean up template defaults for our NewsAPI use case, and publish v0.0.0 to validate the release pipeline end-to-end.

## Success Criteria

- [x] Development environment setup (`uv sync` works, all deps installed)
- [x] All 75 template tests pass
- [x] Code quality checks pass (`ruff check` + `ruff format --check`)
- [x] `app/config.py` updated with news-mcp specific settings (NEWS_API_KEY, CHROMA_HOST, etc.)
- [x] `README.md` rewritten for news-mcp (not template boilerplate)
- [x] `CHANGELOG.md` has v0.0.0 entry
- [x] Server starts cleanly: `uv run news-mcp stdio`
- [x] `docker-compose.yml` has ChromaDB service + NEWS_API_KEY/SUPABASE env vars
- [ ] CI workflow passes on GitHub (PR #1 open, waiting for status checks)
- [ ] PyPI trusted publisher configured (manual step — user action required)
- [ ] v0.0.0 tag pushed → publish workflow succeeds
- [ ] `pip install news-mcp==0.0.0` works in clean env

## Context & Background

The project was generated from `fastmcp-template` (standard variant) and placed in
`mcp-refcache/examples/news-mcp`. The scaffold is clean — 75 tests pass, all dependencies
resolve. This goal is about housekeeping and release pipeline validation before we start
building real tools in Goals 02–05.

Per `.rules`: "First version is always 0.0.0 — Tests both initial implementation AND release workflow."

## What's Already Done

- [x] Project scaffolded from `fastmcp-template` (standard variant)
- [x] GitHub repo created: `l4b4r4b4b4/news-mcp` (public)
- [x] Initial commit pushed
- [x] `uv sync` successful — all deps installed including extra deps:
  - httpx, trafilatura, chromadb, langchain-chroma, langchain-nomic,
    langchain-core, langchain-text-splitters, nomic[local], tiktoken, supabase
- [x] 75 tests pass (`uv run pytest`)

## Tasks

| Task ID | Description | Status | Depends On |
|---------|-------------|--------|------------|
| Task-01 | Clean up config.py for news-mcp settings | 🟢 Complete | — |
| Task-02 | Rewrite README.md and CHANGELOG.md | 🟢 Complete | — |
| Task-03 | Lint, format, verify server starts | 🟢 Complete | Task-01 |
| Task-04 | Configure PyPI trusted publisher & release v0.0.0 | ⚪ Not Started | Task-03, PR #1 merge |

## Task Details

### Task-01: Clean up config.py ✅

Updated `app/config.py` with:
- `news_api_key` — NewsAPI.org API key (optional, required for news tools)
- `chroma_host` / `chroma_port` — ChromaDB server (default: localhost:8100)
- `supabase_url` / `supabase_key` — optional Supabase persistence
- Derived properties: `news_api_enabled`, `chroma_enabled`, `supabase_enabled`
- Organized settings into logical groups with section comments
- `_get_default_sqlite_path()` already uses `news-mcp` (template set it correctly)

### Task-02: Rewrite README and CHANGELOG ✅

- `README.md`: Full rewrite — architecture diagram, env vars table, tools roadmap, Claude Desktop config
- `CHANGELOG.md`: Reset to v0.0.0 (removed template v0.0.1–0.0.3 history)
- `server.py`: Updated instructions with planned tool categories
- `docker-compose.yml`: Added ChromaDB service, NEWS_API_KEY/SUPABASE env vars, healthcheck

### Task-03: Lint, format, verify ✅

- `ruff check . --fix --unsafe-fixes && ruff format .` — all clean
- `uv run pytest` — 75 passing in 2.33s
- `uv run news-mcp stdio` — server starts successfully (FastMCP 2.14.2, News MCP)

### Task-04: Release v0.0.0 — ⚪ Blocked on PR merge

Remaining steps (user action required):
1. Merge PR [#1](https://github.com/l4b4r4b4b4/news-mcp/pull/1) after CI passes
2. Set up PyPI pending trusted publisher at https://pypi.org/manage/account/publishing/
   - Project name: `news-mcp`
   - Owner: `l4b4r4b4b4`
   - Repository: `news-mcp`
   - Workflow: `publish.yml`
   - Environment: `pypi`
3. `git tag -a v0.0.0 -m "Initial release — validates release pipeline"`
4. `git push origin v0.0.0`
5. Verify publish workflow succeeds

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| PyPI name `news-mcp` already taken | High | Low | Check PyPI before tagging; rename if needed |
| Extra deps cause import issues in packaging | Medium | Low | Test `pip install` in clean venv after publish |

## Dependencies

- **Upstream**: None (foundation goal)
- **Downstream**: All goals 02–05 depend on this being complete

## Notes & Decisions

### Why not start building tools immediately?

Tempting to skip 0.0.0 and jump to Goal 02, but the `.rules` philosophy is correct here:
validating the release pipeline *before* adding complexity catches packaging issues early
(missing deps in `[project.dependencies]`, broken imports, etc.). Better to find those
with a minimal codebase than after 2000 lines of tool code.

### Template variant choice: standard

We chose `standard` over `full` because we don't need demo/secret tools — all our tools
will be real NewsAPI integrations. Standard gives us Langfuse tracing out of the box.

### Branch protection is active

The template's post-gen hook set up branch protection rules requiring PRs and 5 status
checks. Direct pushes to `main` are rejected. All changes go through feature branches → PR.
PR #1 created: `feat/goal-01-setup` → `main`.

### What was committed (2026-02-23)

Commit `5851bf2`:
- `app/config.py` — 6 new settings (news_api_key, chroma_host, chroma_port, supabase_url, supabase_key) + 3 properties
- `app/server.py` — rewritten instructions with planned tool categories
- `docker-compose.yml` — ChromaDB service + env vars for all services
- `README.md` — full rewrite (architecture, env vars, roadmap)
- `CHANGELOG.md` — reset to v0.0.0
- `.agent/goals/` — 5 goal scratchpads with detailed task breakdowns