# AI Daily Agent Design

Date: 2026-06-03

## Goal

Build a semi-automatic local intelligence agent for an AI engineer to monitor useful open source projects and AI industry developments every day.

The system should collect raw signals automatically or by command, then let Codex perform the higher-level analysis step: filtering, summarizing, scoring, and writing a local Markdown and HTML report.

The first version focuses on four topics:

- AI Agent
- RAG / knowledge base
- LLM application development
- AI coding

The output is for personal reading only. No external push channel is required.

## Non-Goals

- No separate LLM API key is required in the first version.
- No public web dashboard is required in the first version.
- No automatic external messaging to Feishu, WeChat, DingTalk, email, or Telegram.
- No attempt to fully replace Codex analysis with rule-only summaries.

## Operating Model

The system has two phases.

### Phase 1: Local Collection

A local script collects raw information from configured sources and writes structured files:

```text
data/raw/YYYY-MM-DD.json
data/digests/YYYY-MM-DD-brief.md
```

The collector performs lightweight normalization and deduplication only. It does not make final editorial judgments.

### Phase 2: Codex Report Generation

The user opens Codex and asks:

```text
生成今天 AI 日报
```

Codex reads the daily raw and brief files, selects the most useful items, writes analysis in Chinese, assigns scores, and generates:

```text
reports/YYYY-MM-DD.md
reports/YYYY-MM-DD.html
```

This keeps the report quality high without requiring a configured model API.

## Sources

The collector should support source modules, so sources can be added or disabled independently.

Source selection should favor stable, official, or widely used interfaces first. Smaller aggregation platforms can still be useful, but they should not be required for the system to produce a good daily report.

Source tiers:

- Tier 1 core sources: stable sources that should be enabled by default.
- Tier 2 enrichment sources: useful sources that improve coverage but are not mandatory.
- Tier 3 experimental aggregators: interesting platforms to try when their interfaces are reachable, but always optional.

### Tier 1: GitHub Search

GitHub is the core source for open source project discovery.

Initial queries should cover:

- `AI Agent`
- `RAG`
- `knowledge base LLM`
- `LLM app`
- `AI coding`
- `coding agent`
- `MCP`

Useful repository fields:

- name
- owner
- URL
- description
- stars
- forks
- language
- topics
- created date
- updated date
- pushed date
- README excerpt when available

Ranking signals:

- recent creation
- recent update
- star growth proxy where available
- topic match
- README keyword match
- relevance to the four focus areas

GitHub should remain the primary source because it is closest to the engineering artifacts the user needs to evaluate.

Reference: https://docs.github.com/en/rest/search/search

### Tier 1: Hugging Face

Hugging Face should be used for model, dataset, Space, and paper ecosystem signals.

Target content:

- models related to agents, RAG, coding, embeddings, reranking, and tool use
- datasets relevant to evaluation, instruction tuning, code, retrieval, and agents
- Spaces that demonstrate useful LLM application patterns
- daily papers or paper discussions where available

Useful fields:

- title or repository/model ID
- URL
- task tags
- likes/downloads where available
- updated date
- short description or card metadata

Reference: https://huggingface.co/docs/hub/api

### Tier 1: arXiv

arXiv should be used for research trend discovery, especially for RAG, agents, code generation, evaluation, retrieval, and reasoning.

Target content:

- cs.AI
- cs.CL
- cs.SE
- cs.IR
- papers matching the configured topic keywords

The collector should only store metadata and links. Codex can later decide which papers are worth mentioning in the report.

Reference: https://info.arxiv.org/help/api/user-manual.html

### Tier 1: Hacker News

Hacker News should be used for developer and startup ecosystem signals. It is useful for finding tools and technical discussions before they appear in polished newsletters.

Initial collection should search recent stories and comments for configured keywords such as `agent`, `RAG`, `LLM`, `coding agent`, `MCP`, `Claude Code`, `Codex`, `retrieval`, and `vector database`.

Preferred interfaces:

- Hacker News Firebase API for official item data
- Algolia Hacker News Search API for keyword search when needed

References:

- https://github.com/HackerNews/API
- https://hn.algolia.com/api

### Tier 1: Official AI Company Blogs and Changelogs

Official sources should be used for high-confidence product and platform changes.

Initial official sources:

- OpenAI blog / docs updates
- Anthropic news / docs updates
- Google DeepMind blog
- Hugging Face blog
- LangChain, LlamaIndex, Vercel AI SDK, and other framework release notes

These sources help identify changes that affect engineering choices, API usage, agent frameworks, model capabilities, and deployment patterns.

### Tier 2: Semantic Scholar

Semantic Scholar should be used as an enrichment source for paper metadata and related papers when arXiv results are promising.

Target content:

- paper abstracts
- citation and influence metadata where available
- related papers
- author and venue metadata

Reference: https://api.semanticscholar.org/api-docs/

### Tier 2: Curated Developer Newsletters and Feeds

Curated feeds can be added later if they provide stable RSS feeds or pages that are easy to parse.

Candidate examples:

- The Batch
- Latent Space
- TLDR AI
- Ben's Bites
- Papers with Code feeds if available and stable

These should be treated as commentary sources, not primary evidence. Codex should prefer linking to original projects, papers, docs, or announcements.

### Tier 3: Experimental Aggregators

TensorFeed, HubLens, Horizon, and similar platforms should be supported as optional experimental sources.

They may be useful because they already aggregate signals from AI news, GitHub, Hugging Face, Reddit, Hacker News, or papers. However, they should not be required for the daily report because their public interfaces, long-term stability, rate limits, and data provenance may change.

#### TensorFeed

TensorFeed can be used as an AI industry and ecosystem signal source where public endpoints are available.

Possible target content:

- AI news
- daily summaries
- Hugging Face trending items
- papers
- developer ecosystem signals

Reference: https://tensorfeed.ai/developers

#### HubLens

HubLens can be used as an additional repository discovery source where its public REST API or MCP endpoint is available.

Possible target content:

- topic-based repository discovery
- trending or highly relevant GitHub projects
- metadata that complements GitHub Search

Reference: https://www.hublens.org/

#### Horizon

Horizon can be used as an AI news aggregation source if its public API or project interface is stable enough.

Possible target content:

- AI news
- Hacker News / Reddit / GitHub / Hugging Face style ecosystem signals
- links that may affect engineering practice

Reference: https://github.com/adithya-s-k/Horizon

### Optional Later Sources

These should be easy to add later:

- Hacker News AI-related stories
- Reddit developer communities, only if access and rate limits are acceptable
- Product Hunt, only if the signal quality proves useful
- GitHub release feeds for specific watched repositories

## Configuration

Configuration should live under:

```text
config/
  sources.yaml
  topics.yaml
```

`topics.yaml` defines the focus areas and keywords.

`sources.yaml` defines enabled sources, request limits, timeouts, and source-specific settings.

Example topic structure:

```yaml
topics:
  - id: ai_agent
    name: AI Agent
    keywords:
      - agent
      - autonomous agent
      - tool use
      - workflow
      - multi-agent
      - MCP
  - id: rag
    name: RAG / knowledge base
    keywords:
      - RAG
      - retrieval
      - vector database
      - knowledge base
      - embeddings
  - id: llm_app
    name: LLM application development
    keywords:
      - LLM app
      - prompt
      - eval
      - observability
      - workflow
  - id: ai_coding
    name: AI coding
    keywords:
      - coding agent
      - code generation
      - code review
      - developer tool
      - IDE
```

## Data Model

The daily raw file should use a stable structure:

```json
{
  "date": "2026-06-03",
  "generated_at": "2026-06-03T09:00:00+08:00",
  "topics": ["ai_agent", "rag", "llm_app", "ai_coding"],
  "source_runs": [
    {
      "source": "github_search",
      "status": "ok",
      "item_count": 25
    },
    {
      "source": "tensorfeed",
      "status": "failed",
      "error": "timeout"
    }
  ],
  "items": [
    {
      "id": "github:owner/repo",
      "source": "github_search",
      "type": "repository",
      "title": "owner/repo",
      "url": "https://github.com/owner/repo",
      "summary": "Short source-provided or collected summary",
      "topics": ["ai_agent"],
      "metadata": {
        "stars": 1234,
        "forks": 56,
        "language": "Python",
        "created_at": "2026-05-30T00:00:00Z",
        "updated_at": "2026-06-03T00:00:00Z"
      }
    }
  ]
}
```

The collector should also maintain a lightweight seen index:

```text
data/seen/repos.json
data/seen/links.json
```

This allows Codex to distinguish newly discovered items from repeated items.

## Report Format

The Markdown report should be written in Chinese and optimized for quick reading.

Suggested sections:

1. 今日结论
2. 开源项目精选
3. AI 圈动态
4. 项目雷达评分
5. 可行动清单
6. 原始来源索引

Each selected open source project should include:

- 项目名
- 链接
- 方向标签
- 一句话用途
- 为什么对开发有用
- 可借鉴点
- 风险 / 成熟度
- 建议动作

Project scoring dimensions:

- 开发价值
- 落地可能性
- 新颖性
- 成熟度
- 与公司智能体方向相关性

Recommended actions:

- 今天可试用
- 值得收藏
- 暂时观察
- 可转成内部需求 / 技术方案

## HTML Rendering

The HTML report should be generated from Markdown for local reading.

The first version can use a simple static template:

- readable typography
- table styling
- clear section hierarchy
- local-only assets
- no JavaScript requirement

The HTML file should be directly openable from the filesystem.

## Directory Structure

```text
zixun/
  config/
    sources.yaml
    topics.yaml
  data/
    raw/
    digests/
    seen/
  reports/
  scripts/
    collect_daily.py
    render_html.py
  docs/
    superpowers/
      specs/
        2026-06-03-ai-daily-agent-design.md
```

## Error Handling

Each source is isolated. A failure in one source must not stop the whole collection run.

If a source fails, the collector records it in `source_runs`:

```json
{
  "source": "tensorfeed",
  "status": "failed",
  "error": "timeout"
}
```

The digest should include a short source status summary so Codex can mention missing sources in the final report when relevant.

Network timeouts, HTTP errors, malformed responses, and empty result sets should be handled explicitly.

## Testing Strategy

The first version should include focused tests for:

- configuration loading
- topic keyword matching
- source failure isolation
- raw JSON schema stability
- seen index updates
- Markdown-to-HTML rendering

Tests should avoid depending on live network access. Source clients should be testable with mocked responses or fixture data.

## Initial Implementation Plan Preview

After this design is approved, the implementation plan should cover:

1. Create project structure and configuration files.
2. Implement data models and utility helpers.
3. Implement GitHub Search collection.
4. Implement optional source clients for TensorFeed, HubLens, and Horizon with graceful failure.
5. Implement collector orchestration.
6. Implement brief Markdown generation.
7. Implement Markdown-to-HTML rendering.
8. Add focused tests and fixtures.
9. Add a README with the daily workflow.

## Open Decisions

No blocking open decisions remain for the first version.

Future improvements may include:

- weekly reports
- local project radar database
- Windows Task Scheduler setup
- richer HTML styling
- external push channels if needed later
