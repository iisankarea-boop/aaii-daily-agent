# AI Daily Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a semi-automatic local AI daily report system that collects raw signals and lets Codex turn them into Markdown/HTML reports.

**Architecture:** A Python standard-library CLI collects configured sources into stable JSON and Markdown brief files. Source clients are isolated behind small functions so each source can fail without stopping the daily run. A separate renderer converts Markdown reports to local HTML.

**Tech Stack:** Python 3 standard library, `unittest`, JSON, simple YAML-like config files, GitHub/Hacker News/arXiv/Hugging Face HTTP APIs where available.

---

## File Structure

- Create `config/topics.yaml`: topic IDs, display names, and keywords.
- Create `config/sources.yaml`: enabled sources, limits, and timeouts.
- Create `scripts/zixun/__init__.py`: package marker.
- Create `scripts/zixun/config.py`: parse the simple YAML-like config files.
- Create `scripts/zixun/models.py`: normalize source runs and items.
- Create `scripts/zixun/http.py`: standard-library HTTP JSON/text helper with timeout support.
- Create `scripts/zixun/sources.py`: GitHub, Hacker News, arXiv, Hugging Face, and experimental source collection.
- Create `scripts/zixun/collector.py`: orchestrate source collection, dedupe items, update seen index, write raw JSON and brief Markdown.
- Create `scripts/zixun/render.py`: convert Markdown reports to static HTML.
- Create `scripts/collect_daily.py`: CLI entry point for daily collection.
- Create `scripts/render_html.py`: CLI entry point for report rendering.
- Create `tests/test_config.py`: config parser behavior.
- Create `tests/test_models.py`: item normalization and dedupe behavior.
- Create `tests/test_collector.py`: source failure isolation and output generation.
- Create `tests/test_render.py`: Markdown to HTML rendering.
- Create `README.md`: daily workflow and Codex prompt.

## Task 1: Project Skeleton and Config Parser

**Files:**
- Create: `config/topics.yaml`
- Create: `config/sources.yaml`
- Create: `scripts/zixun/__init__.py`
- Create: `scripts/zixun/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write failing tests for config loading**

```python
from pathlib import Path
import tempfile
import unittest

from scripts.zixun.config import load_config


class ConfigTests(unittest.TestCase):
    def test_loads_topics_and_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config_dir = root / "config"
            config_dir.mkdir()
            (config_dir / "topics.yaml").write_text(
                "topics:\n"
                "  - id: ai_agent\n"
                "    name: AI Agent\n"
                "    keywords:\n"
                "      - agent\n"
                "      - tool use\n",
                encoding="utf-8",
            )
            (config_dir / "sources.yaml").write_text(
                "sources:\n"
                "  github:\n"
                "    enabled: true\n"
                "    limit: 5\n"
                "    timeout_seconds: 3\n",
                encoding="utf-8",
            )

            config = load_config(root)

        self.assertEqual(config.topics[0]["id"], "ai_agent")
        self.assertEqual(config.topics[0]["keywords"], ["agent", "tool use"])
        self.assertTrue(config.sources["github"]["enabled"])
        self.assertEqual(config.sources["github"]["limit"], 5)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_config -v`

Expected: FAIL with `ModuleNotFoundError` because `scripts.zixun.config` does not exist yet.

- [ ] **Step 3: Implement minimal config parser and default config files**

Create `config/topics.yaml`:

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
      - rerank
  - id: llm_app
    name: LLM application development
    keywords:
      - LLM app
      - prompt
      - eval
      - observability
      - workflow
      - structured output
  - id: ai_coding
    name: AI coding
    keywords:
      - coding agent
      - code generation
      - code review
      - developer tool
      - IDE
      - pair programming
```

Create `config/sources.yaml`:

```yaml
sources:
  github:
    enabled: true
    limit: 20
    timeout_seconds: 12
  hacker_news:
    enabled: true
    limit: 20
    timeout_seconds: 12
  arxiv:
    enabled: true
    limit: 20
    timeout_seconds: 12
  hugging_face:
    enabled: true
    limit: 20
    timeout_seconds: 12
  official_feeds:
    enabled: true
    limit: 20
    timeout_seconds: 12
  experimental_aggregators:
    enabled: false
    limit: 20
    timeout_seconds: 12
```

Implement `scripts/zixun/config.py` with a small parser that supports this exact mapping/list/scalar subset and returns `AppConfig(topics, sources)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_config -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add config scripts/zixun tests/test_config.py
git commit -m "feat: add config loading"
```

## Task 2: Models and Dedupe

**Files:**
- Create: `scripts/zixun/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write failing tests for item IDs and dedupe**

```python
import unittest

from scripts.zixun.models import SourceItem, dedupe_items


class ModelTests(unittest.TestCase):
    def test_source_item_generates_stable_link_id(self):
        item = SourceItem(
            source="github",
            type="repository",
            title="owner/repo",
            url="https://github.com/owner/repo",
            summary="Useful agent framework",
            topics=["ai_agent"],
            metadata={"stars": 10},
        )

        self.assertEqual(item.id, "github:https://github.com/owner/repo")
        self.assertEqual(item.to_dict()["metadata"]["stars"], 10)

    def test_dedupe_keeps_first_item_for_same_url(self):
        first = SourceItem("github", "repository", "A", "https://x.test/a", "", [], {})
        second = SourceItem("hublens", "repository", "A copy", "https://x.test/a", "", [], {})

        result = dedupe_items([first, second])

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].source, "github")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_models -v`

Expected: FAIL with `ModuleNotFoundError` because `scripts.zixun.models` does not exist yet.

- [ ] **Step 3: Implement models and dedupe**

Implement a `SourceItem` dataclass, `SourceRun` dataclass, `to_dict()` methods, and `dedupe_items(items)` that keeps the first item per normalized URL.

- [ ] **Step 4: Run model tests**

Run: `python -m unittest tests.test_models -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/zixun/models.py tests/test_models.py
git commit -m "feat: add collection models"
```

## Task 3: Collector Orchestration

**Files:**
- Create: `scripts/zixun/collector.py`
- Create: `scripts/collect_daily.py`
- Test: `tests/test_collector.py`

- [ ] **Step 1: Write failing tests for source failure isolation and output files**

```python
from pathlib import Path
import json
import tempfile
import unittest

from scripts.zixun.collector import collect_daily
from scripts.zixun.models import SourceItem


class CollectorTests(unittest.TestCase):
    def test_collect_daily_writes_raw_and_digest_when_one_source_fails(self):
        def ok_source(config, topics):
            return [SourceItem("ok", "link", "Agent tool", "https://x.test/agent", "summary", ["ai_agent"], {})]

        def bad_source(config, topics):
            raise RuntimeError("network down")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = collect_daily(
                root=root,
                date_string="2026-06-03",
                topics=[{"id": "ai_agent", "name": "AI Agent", "keywords": ["agent"]}],
                source_configs={"ok": {"enabled": True}, "bad": {"enabled": True}},
                source_functions={"ok": ok_source, "bad": bad_source},
            )

            raw_path = root / "data" / "raw" / "2026-06-03.json"
            digest_path = root / "data" / "digests" / "2026-06-03-brief.md"
            raw = json.loads(raw_path.read_text(encoding="utf-8"))

        self.assertEqual(result.item_count, 1)
        self.assertTrue(raw_path.exists())
        self.assertTrue(digest_path.exists())
        self.assertEqual(raw["source_runs"][1]["status"], "failed")
        self.assertIn("Agent tool", raw["items"][0]["title"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_collector -v`

Expected: FAIL because `scripts.zixun.collector` does not exist yet.

- [ ] **Step 3: Implement collector orchestration**

Implement `collect_daily(...)` to:

- create `data/raw`, `data/digests`, and `data/seen`
- run each enabled source inside `try/except`
- collect `SourceRun` status records
- dedupe items
- write raw JSON
- write brief Markdown
- update `data/seen/links.json`

- [ ] **Step 4: Run collector tests**

Run: `python -m unittest tests.test_collector -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/zixun/collector.py scripts/collect_daily.py tests/test_collector.py
git commit -m "feat: add daily collector"
```

## Task 4: Source Clients

**Files:**
- Create: `scripts/zixun/http.py`
- Create: `scripts/zixun/sources.py`
- Test: `tests/test_sources.py`

- [ ] **Step 1: Write failing tests for source response normalization**

```python
import unittest

from scripts.zixun.sources import parse_github_repositories, parse_hn_hits, parse_arxiv_feed


class SourceTests(unittest.TestCase):
    def test_parse_github_repositories(self):
        data = {"items": [{"full_name": "owner/repo", "html_url": "https://github.com/owner/repo", "description": "agent tool", "stargazers_count": 7, "forks_count": 2, "language": "Python", "topics": ["agent"], "created_at": "2026-06-01T00:00:00Z", "updated_at": "2026-06-02T00:00:00Z", "pushed_at": "2026-06-03T00:00:00Z"}]}

        items = parse_github_repositories(data, ["ai_agent"])

        self.assertEqual(items[0].title, "owner/repo")
        self.assertEqual(items[0].metadata["stars"], 7)

    def test_parse_hn_hits_skips_items_without_url(self):
        data = {"hits": [{"title": "LLM tool", "url": "https://x.test/tool", "points": 10}, {"title": "No URL"}]}

        items = parse_hn_hits(data, ["llm_app"])

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, "hacker_news")

    def test_parse_arxiv_feed_extracts_entries(self):
        xml = "<?xml version='1.0'?><feed xmlns='http://www.w3.org/2005/Atom'><entry><title>Agent RAG</title><id>https://arxiv.org/abs/1234.5678</id><summary>Research summary</summary><updated>2026-06-03T00:00:00Z</updated></entry></feed>"

        items = parse_arxiv_feed(xml, ["rag"])

        self.assertEqual(items[0].type, "paper")
        self.assertEqual(items[0].url, "https://arxiv.org/abs/1234.5678")
```

- [ ] **Step 2: Run source tests to verify they fail**

Run: `python -m unittest tests.test_sources -v`

Expected: FAIL because source parser functions do not exist yet.

- [ ] **Step 3: Implement source parsers and live collectors**

Implement:

- `fetch_json(url, timeout_seconds)`
- `fetch_text(url, timeout_seconds)`
- `parse_github_repositories(data, topic_ids)`
- `parse_hn_hits(data, topic_ids)`
- `parse_arxiv_feed(xml_text, topic_ids)`
- `collect_github(config, topics)`
- `collect_hacker_news(config, topics)`
- `collect_arxiv(config, topics)`
- `collect_hugging_face(config, topics)`
- `collect_official_feeds(config, topics)`
- `default_source_functions()`

- [ ] **Step 4: Run source tests**

Run: `python -m unittest tests.test_sources -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/zixun/http.py scripts/zixun/sources.py tests/test_sources.py
git commit -m "feat: add source clients"
```

## Task 5: HTML Rendering

**Files:**
- Create: `scripts/zixun/render.py`
- Create: `scripts/render_html.py`
- Test: `tests/test_render.py`

- [ ] **Step 1: Write failing render test**

```python
from pathlib import Path
import tempfile
import unittest

from scripts.zixun.render import render_markdown_to_html


class RenderTests(unittest.TestCase):
    def test_render_markdown_to_html_escapes_text_and_keeps_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "report.md"
            html = root / "report.html"
            md.write_text("# 今日结论\n\n- Agent <tool>\n", encoding="utf-8")

            render_markdown_to_html(md, html)

            content = html.read_text(encoding="utf-8")

        self.assertIn("<h1>今日结论</h1>", content)
        self.assertIn("Agent &lt;tool&gt;", content)
```

- [ ] **Step 2: Run render test to verify it fails**

Run: `python -m unittest tests.test_render -v`

Expected: FAIL because `scripts.zixun.render` does not exist yet.

- [ ] **Step 3: Implement Markdown-to-HTML renderer**

Implement a small renderer for headings, bullets, paragraphs, links, and code blocks with HTML escaping.

- [ ] **Step 4: Run render tests**

Run: `python -m unittest tests.test_render -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/zixun/render.py scripts/render_html.py tests/test_render.py
git commit -m "feat: add local html rendering"
```

## Task 6: Documentation and Final Verification

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README**

Include:

- purpose
- daily collection command
- Codex prompt for report generation
- raw/digest/report paths
- optional HTML render command
- Windows Task Scheduler note

- [ ] **Step 2: Run all tests**

Run: `python -m unittest discover -v`

Expected: all tests pass.

- [ ] **Step 3: Run a dry daily collection**

Run: `python scripts/collect_daily.py --date 2026-06-03`

Expected:

- `data/raw/2026-06-03.json` exists
- `data/digests/2026-06-03-brief.md` exists
- source failures, if any, are recorded instead of crashing

- [ ] **Step 4: Commit**

```bash
git add README.md data/raw/2026-06-03.json data/digests/2026-06-03-brief.md data/seen/links.json
git commit -m "docs: add daily workflow"
```

## Self-Review

- Spec coverage: the plan covers local collection, Codex report generation input files, stable source tiers, failure isolation, raw JSON, brief Markdown, HTML rendering, config, seen index, tests, and README workflow.
- Completeness scan: no task uses unfinished filler language.
- Type consistency: `SourceItem`, `SourceRun`, `collect_daily`, `render_markdown_to_html`, and source parser function names are used consistently across tasks.
