# Weekly Agent Radar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a weekly context flow and prompt updates so the project can generate weekly AI/Agent trend analysis without changing the daily collection flow.

**Architecture:** Add a focused weekly module that reads existing local daily raw/report files and writes a Markdown context file. Add a CLI wrapper, tests, and prompt updates for Agent early-signal detection.

**Tech Stack:** Python standard library, unittest, existing Markdown-to-HTML renderer.

---

### Task 1: Weekly Context Module

**Files:**
- Create: `scripts/zixun/weekly.py`
- Test: `tests/test_weekly.py`

- [ ] **Step 1: Write failing tests**

Add tests for date range, context writing, and missing-day reporting.

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest tests.test_weekly -v`

Expected: import failure because `scripts.zixun.weekly` does not exist.

- [ ] **Step 3: Implement minimal module**

Implement `weekly_date_range` and `build_weekly_context`.

- [ ] **Step 4: Run tests to verify pass**

Run: `python -m unittest tests.test_weekly -v`

Expected: all weekly tests pass.

### Task 2: Weekly CLI

**Files:**
- Create: `scripts/build_weekly_context.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Write failing CLI test**

Add a test that `python scripts/build_weekly_context.py --help` exits with code 0 and mentions weekly context.

- [ ] **Step 2: Run test to verify failure**

Run: `python -m unittest tests.test_cli -v`

Expected: failure because the script does not exist.

- [ ] **Step 3: Implement CLI**

Add argparse support for `--end-date` and `--days`.

- [ ] **Step 4: Run test to verify pass**

Run: `python -m unittest tests.test_cli -v`

Expected: CLI tests pass.

### Task 3: Prompt Updates

**Files:**
- Modify: `prompts/daily_report.md`
- Create: `prompts/weekly_report.md`
- Modify: `README.md`

- [ ] **Step 1: Add daily Agent early-signal section**

Append explicit rules for "Agent 早期信号预警" to the daily prompt.

- [ ] **Step 2: Add weekly report prompt**

Create a weekly prompt that consumes `data/weekly/*-context.md` and outputs `reports/weekly/*.md` plus HTML.

- [ ] **Step 3: Document usage**

Update README with weekly context and weekly report commands.

### Task 4: Verification

**Files:**
- Generated: `data/weekly/2026-06-01_to_2026-06-07-context.md`

- [ ] **Step 1: Run full tests**

Run: `python -m unittest discover -s tests -v`

Expected: all tests pass.

- [ ] **Step 2: Generate current weekly context**

Run: `python scripts/build_weekly_context.py --end-date 2026-06-08`

Expected: writes `data/weekly/2026-06-01_to_2026-06-07-context.md`.

- [ ] **Step 3: Inspect key phrases**

Run: `rg -n "Agent|MCP|skills|harness|2026-06-01_to_2026-06-07" data/weekly/2026-06-01_to_2026-06-07-context.md prompts/weekly_report.md prompts/daily_report.md`

Expected: key Agent radar phrases are present.
