# Goal 01: Initial Setup & Release v0.0.0

> **Status**: 🟡 In Progress
> **Priority**: Critical
> **Created**: 2026-02-23
> **Updated**: 2026-02-23

## Overview

Validate the scaffolded project works correctly, clean up template defaults for our NewsAPI use case, and publish v0.0.0 to validate the release pipeline end-to-end.

## Success Criteria

- [x] Development environment setup (`uv sync` works, all deps installed)
- [x] All 75 template tests pass
- [ ] Code quality checks pass (`ruff check` + `ruff format --check`)
- [ ] `app/config.py` updated with news-mcp specific settings (NEWS_API_KEY, CHROMA_HOST, etc.)
- [ ] `README.md` rewritten for news-mcp (not template boilerplate)
- [ ] `CHANGELOG.md` has v0.0.0 entry
- [ ] Server starts cleanly: `uv run news-mcp stdio`
- [ ] CI workflow passes on GitHub
- [ ] PyPI trusted publisher configured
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
| Task-01 | Clean up config.py for news-mcp settings | ⚪ Not Started | — |
| Task-02 | Rewrite README.md and CHANGELOG.md | ⚪ Not Started | — |
| Task-03 | Lint, format, verify server starts | ⚪ Not Started | Task-01 |
| Task-04 | Configure PyPI trusted publisher & release v0.0.0 | ⚪ Not Started | Task-03 |

## Task Details

### Task-01: Clean up config.py

Update `app/config.py` to include news-mcp specific settings:
- `NEWS_API_KEY` (required for NewsAPI.org)
- `CHROMA_HOST` / `CHROMA_PORT` (for thin client → server)
- `SUPABASE_URL` / `SUPABASE_KEY` (optional at this stage)
- Keep existing cache/langfuse settings from template
- Update `_get_default_sqlite_path()` to use `news-mcp` not template name

### Task-02: Rewrite README and CHANGELOG

- `README.md`: Project description, planned features, quick start, env vars
- `CHANGELOG.md`: v0.0.0 entry — "Initial scaffolded release"
- Remove any template-specific boilerplate that doesn't apply

### Task-03: Lint, format, verify

- `ruff check . --fix --unsafe-fixes && ruff format .`
- `uv run pytest` — confirm still 75 passing
- `uv run news-mcp stdio` — verify server starts (Ctrl+C after)

### Task-04: Release v0.0.0

- Set up PyPI pending trusted publisher (manual step — user action required)
- `git tag -a v0.0.0 -m "Initial release — validates release pipeline"`
- `git push origin v0.0.0`
- Verify publish workflow succeeds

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