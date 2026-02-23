# NewsAPI.org API Specification

> Local reference for news-mcp development. Source: https://newsapi.org/docs
>
> **Base URL**: `https://newsapi.org`
> **Auth**: `X-Api-Key` header (preferred) or `apiKey` query parameter
> **Free Tier**: 100 requests/day, articles up to 1 month old, content truncated to 200 chars

---

## Endpoints

### 1. Top Headlines — `GET /v2/top-headlines`

Live top and breaking headlines. Articles sorted by earliest published first.

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `apiKey` | string | **Yes** | API key. Prefer `X-Api-Key` header instead. |
| `country` | string | No | 2-letter ISO 3166-1 code (e.g. `us`, `gb`, `de`). **Cannot mix with `sources`.** |
| `category` | string | No | One of: `business`, `entertainment`, `general`, `health`, `science`, `sports`, `technology`. **Cannot mix with `sources`.** |
| `sources` | string | No | Comma-separated source IDs (e.g. `bbc-news,cnn`). **Cannot mix with `country` or `category`.** |
| `q` | string | No | Keywords or phrase to search for. |
| `pageSize` | int | No | Results per page. Default: `20`, max: `100`. |
| `page` | int | No | Page number for pagination. |

#### Constraints

- Must provide at least one of: `country`, `category`, `sources`, or `q`.
- `sources` is mutually exclusive with `country` and `category`.

#### Example

```
GET /v2/top-headlines?country=us&category=technology&pageSize=10
X-Api-Key: YOUR_KEY
```

---

### 2. Everything — `GET /v2/everything`

Search millions of articles from 150,000+ sources. Best for article discovery and analysis.

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `apiKey` | string | **Yes** | API key. Prefer `X-Api-Key` header instead. |
| `q` | string | No* | Keywords/phrases to search for. Max 500 chars, URL-encoded. Supports advanced syntax: `"exact phrase"`, `+required`, `-excluded`, `AND`, `OR`, `NOT`, parentheses. |
| `searchIn` | string | No | Fields to search: `title`, `description`, `content`. Comma-separated. Default: all fields. |
| `sources` | string | No | Comma-separated source IDs (max 20). |
| `domains` | string | No | Comma-separated domains (e.g. `bbc.co.uk,techcrunch.com`). |
| `excludeDomains` | string | No | Comma-separated domains to exclude. |
| `from` | string | No | Oldest article date. ISO 8601 format (e.g. `2026-02-23` or `2026-02-23T22:30:01`). |
| `to` | string | No | Newest article date. ISO 8601 format. |
| `language` | string | No | 2-letter ISO 639-1 code. Options: `ar`, `de`, `en`, `es`, `fr`, `he`, `it`, `nl`, `no`, `pt`, `ru`, `sv`, `ud`, `zh`. Default: all. |
| `sortBy` | string | No | Sort order: `relevancy`, `popularity`, `publishedAt` (default). |
| `pageSize` | int | No | Results per page. Default: `100`, max: `100`. |
| `page` | int | No | Page number for pagination. |

*At least one of `q`, `sources`, or `domains` is required.

#### Advanced Query Syntax

| Syntax | Example | Meaning |
|--------|---------|---------|
| `"..."` | `"climate change"` | Exact phrase match |
| `+word` | `+bitcoin` | Must appear |
| `-word` | `-bitcoin` | Must not appear |
| `AND` | `crypto AND ethereum` | Both must appear |
| `OR` | `ethereum OR litecoin` | Either can appear |
| `NOT` | `crypto NOT bitcoin` | Exclude term |
| `()` | `crypto AND (ethereum OR litecoin) NOT bitcoin` | Group operators |

#### Example

```
GET /v2/everything?q=climate+change&language=en&sortBy=publishedAt&pageSize=20
X-Api-Key: YOUR_KEY
```

---

### 3. Sources — `GET /v2/top-headlines/sources`

List available news sources for the top-headlines endpoint.

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `apiKey` | string | **Yes** | API key. Prefer `X-Api-Key` header instead. |
| `category` | string | No | Filter by category: `business`, `entertainment`, `general`, `health`, `science`, `sports`, `technology`. |
| `language` | string | No | Filter by language: `ar`, `de`, `en`, `es`, `fr`, `he`, `it`, `nl`, `no`, `pt`, `ru`, `sv`, `ud`, `zh`. |
| `country` | string | No | Filter by country (2-letter ISO 3166-1): `ae`, `ar`, `at`, `au`, `be`, `bg`, `br`, `ca`, `ch`, `cn`, `co`, `cu`, `cz`, `de`, `eg`, `fr`, `gb`, `gr`, `hk`, `hu`, `id`, `ie`, `il`, `in`, `it`, `jp`, `kr`, `lt`, `lv`, `ma`, `mx`, `my`, `ng`, `nl`, `no`, `nz`, `ph`, `pl`, `pt`, `ro`, `rs`, `ru`, `sa`, `se`, `sg`, `si`, `sk`, `th`, `tr`, `tw`, `ua`, `us`, `ve`, `za`. |

#### Example

```
GET /v2/top-headlines/sources?language=en&country=us
X-Api-Key: YOUR_KEY
```

---

## Response Schemas

### Article Search Response (top-headlines, everything)

```json
{
  "status": "ok",
  "totalResults": 34,
  "articles": [
    {
      "source": {
        "id": "bbc-news",
        "name": "BBC News"
      },
      "author": "Author Name",
      "title": "Article headline",
      "description": "A snippet or description of the article.",
      "url": "https://example.com/article",
      "urlToImage": "https://example.com/image.jpg",
      "publishedAt": "2026-02-23T10:30:00Z",
      "content": "The unformatted content of the article, truncated to 200 chars... [+1234 chars]"
    }
  ]
}
```

#### Article Object

| Field | Type | Description |
|-------|------|-------------|
| `source` | object | `{id: string \| null, name: string}` — Source identifier and display name |
| `author` | string \| null | Article author |
| `title` | string | Headline or title |
| `description` | string \| null | Description or snippet |
| `url` | string | Direct URL to the article |
| `urlToImage` | string \| null | URL to a relevant image |
| `publishedAt` | string | ISO 8601 datetime in UTC |
| `content` | string \| null | **Truncated to 200 chars.** Ends with `[+N chars]` indicating remaining length. |

### Source List Response (sources)

```json
{
  "status": "ok",
  "sources": [
    {
      "id": "bbc-news",
      "name": "BBC News",
      "description": "Use BBC News for up-to-the-minute news...",
      "url": "https://www.bbc.co.uk/news",
      "category": "general",
      "language": "en",
      "country": "gb"
    }
  ]
}
```

#### Source Object

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Source identifier (use with other endpoints) |
| `name` | string | Display name |
| `description` | string | Description of the source |
| `url` | string | Homepage URL |
| `category` | string | One of: `business`, `entertainment`, `general`, `health`, `science`, `sports`, `technology` |
| `language` | string | ISO 639-1 language code |
| `country` | string | ISO 3166-1 alpha-2 country code |

### Error Response

```json
{
  "status": "error",
  "code": "apiKeyInvalid",
  "message": "Your API key is invalid or incorrect."
}
```

#### Known Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `apiKeyDisabled` | 401 | API key has been disabled |
| `apiKeyExhausted` | 429 | Daily quota exhausted (free tier: 100/day) |
| `apiKeyInvalid` | 401 | Invalid API key |
| `apiKeyMissing` | 401 | No API key provided |
| `parameterInvalid` | 400 | Invalid parameter value |
| `parametersMissing` | 400 | Required parameters missing |
| `rateLimited` | 429 | Too many requests in short time |
| `sourcesTooMany` | 400 | Too many sources (max 20 for everything) |
| `sourceDoesNotExist` | 400 | Source ID not recognized |
| `unexpectedError` | 500 | Server-side error |

---

## Free Tier Limitations

| Constraint | Value |
|------------|-------|
| Requests per day | 100 |
| Article age | Up to 1 month old |
| Content field | Truncated to ~200 chars |
| Sources per request | Max 20 (everything endpoint) |
| Results per page | Max 100 |
| Commercial use | Not allowed |
| Rate limit | Undocumented, but aggressive caching recommended |

---

## Caching Strategy for news-mcp

| Endpoint | Recommended TTL | Rationale |
|----------|----------------|-----------|
| `/v2/top-headlines` | 30 minutes | Headlines change frequently but 100 req/day limit demands caching |
| `/v2/everything` | 1 hour | Search results are more stable; articles don't change after publication |
| `/v2/top-headlines/sources` | 24 hours | Source list rarely changes |
| Article content (extracted) | Permanent (versioned) | Content at a point in time is immutable; new fetch = new version if changed |

With these TTLs and assuming a mix of tool calls:
- ~48 headline queries/day (every 30 min)
- ~24 everything queries/day (every hour)
- ~1 sources query/day
- = **~73 API calls/day** — safely under the 100/day limit

---

## Mapping to news-mcp Pydantic Models

```
NewsAPI Response          →  Pydantic Model
─────────────────────────────────────────────
article.source            →  ArticleSource(id, name)
article                   →  Article(source, author, title, description, url, ...)
articles response         →  ArticleSearchResponse(status, total_results, articles)
source                    →  Source(id, name, description, url, category, language, country)
sources response          →  SourceListResponse(status, sources)
error response            →  NewsAPIError(status, code, message)
```

## Mapping to Supabase Tables

```
NewsAPI Source     →  sources table (id as PK)
NewsAPI Article    →  articles table (url as UNIQUE)
                   →  article_versions table (extracted content per fetch)
```
