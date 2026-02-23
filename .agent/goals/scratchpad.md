# Goals Index & Tracking Scratchpad

> Central hub for tracking all goals in News MCP

---

## Active Goals

| ID | Goal Name | Status | Priority | Last Updated |
|----|-----------|--------|----------|--------------|
| 01 | Initial Setup & Release v0.0.0 | 🟡 In Progress | Critical | 2026-02-23 |
| 02 | NewsAPI Client & Search Tools | ⚪ Not Started | High | 2026-02-23 |
| 03 | Article Content Extraction & Versioning | ⚪ Not Started | High | 2026-02-23 |
| 04 | ChromaDB Semantic Search & Retrieval | ⚪ Not Started | High | 2026-02-23 |
| 05 | Supabase Persistence & Migrations | ⚪ Not Started | Medium | 2026-02-23 |

---

## Status Legend

- 🟢 **Complete** — Goal achieved and verified
- 🟡 **In Progress** — Actively being worked on
- 🔴 **Blocked** — Waiting on external dependency or decision
- ⚪ **Not Started** — Planned but not yet begun
- ⚫ **Archived** — Abandoned or superseded

---

## Priority Levels

- **Critical** — Blocking other work or system stability
- **High** — Important for near-term objectives
- **Medium** — Should be addressed when time permits
- **Low** — Nice to have, no urgency

---

## Quick Links

- [00-Template-Goal](./00-Template-Goal/scratchpad.md) — Template for new goals
- [01-Initial-Setup-And-Release](./01-Initial-Setup-And-Release/scratchpad.md) — Validate scaffolded project, fix config, publish 0.0.0
- [02-NewsAPI-Client-And-Search-Tools](./02-NewsAPI-Client-And-Search-Tools/scratchpad.md) — httpx client, Pydantic models, search/headlines/sources MCP tools
- [03-Article-Content-Extraction-And-Versioning](./03-Article-Content-Extraction-And-Versioning/scratchpad.md) — trafilatura extraction, content hashing, version-aware data model
- [04-ChromaDB-Semantic-Search-And-Retrieval](./04-ChromaDB-Semantic-Search-And-Retrieval/scratchpad.md) — Chroma server (thin client), auto-index-on-search, article chunker
- [05-Supabase-Persistence-And-Migrations](./05-Supabase-Persistence-And-Migrations/scratchpad.md) — SQL migrations, Supabase client, sync Chroma tracking

---

## Dependency Graph

```
Goal 01 (Setup & Release 0.0.0)
  └──▶ Goal 02 (NewsAPI Client & Search Tools)
         └──▶ Goal 03 (Article Extraction & Versioning)
                ├──▶ Goal 04 (ChromaDB Semantic Search)
                └──▶ Goal 05 (Supabase Persistence & Migrations)
```

- **Goal 01** is the foundation — validates the scaffold works and release pipeline is healthy.
- **Goal 02** introduces the core NewsAPI integration — the primary data source.
- **Goal 03** builds on Goal 02's raw API data with full-text extraction and the versioning data model.
- **Goal 04** and **Goal 05** both depend on Goal 03's data model but are independent of each other.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   MCP Clients (Agents)              │
└──────────────────────┬──────────────────────────────┘
                       │ MCP Protocol (stdio / streamable-http)
┌──────────────────────▼──────────────────────────────┐
│              FastMCP Server (server.py)              │
│  ┌────────────────────────────────────────────────┐ │
│  │ RefCache (preview, pagination, access control) │ │
│  └────────────────────────────────────────────────┘ │
│  ┌──────────┐ ┌──────────────┐ ┌────────────────┐  │
│  │ Search   │ │ Extraction & │ │ Semantic Search │  │
│  │ Tools    │ │ Versioning   │ │ Tools           │  │
│  │ (Goal 2) │ │ (Goal 3)     │ │ (Goal 4)        │  │
│  └────┬─────┘ └──────┬───────┘ └───────┬────────┘  │
│       │              │                  │            │
│  ┌────▼─────┐  ┌─────▼──────┐  ┌───────▼────────┐  │
│  │ NewsAPI  │  │ trafilatura│  │ ChromaDB       │  │
│  │ (httpx)  │  │ extractor  │  │ (thin client)  │  │
│  └──────────┘  └────────────┘  └───────┬────────┘  │
│                                        │            │
│  ┌─────────────────────────────────────▼─────────┐  │
│  │         Supabase (Goal 5)                     │  │
│  │  articles │ article_versions │ tracking       │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
         ▲                              ▲
         │                              │
   ┌─────┴──────┐              ┌────────┴───────┐
   │ NewsAPI.org │              │ ChromaDB Server│
   │ (external)  │              │ (Docker)       │
   └─────────────┘              └────────────────┘
```

---

## Goal Creation Guidelines

1. **Copy from template:** Use `00-Template-Goal/` as starting point
2. **Follow numbering:** Goals are `01-10-*`, tasks are `Task-01-*`
3. **Update this index:** Add new goals to the table above
4. **Reference, don't duplicate:** Link to detailed scratchpads instead of copying content

---

## Notes

- Each goal has its own directory under `.agent/goals/`
- Goals contain a `scratchpad.md` and one or more `Task-XX/` subdirectories
- Tasks are atomic, actionable units of work within a goal
- Follow `.rules` workflow: Research → Plan → Pitch → Implement → Document

---

## Recent Activity

- **2026-02-23:** Project generated from fastmcp-template (standard variant)
- **2026-02-23:** 75 template tests passing, all deps installed
- **2026-02-23:** Goals 01–05 planned based on high-level architecture discussion
- **2026-02-23:** Goal 01 in progress — validating scaffold, preparing 0.0.0 release