# Zixun AI Daily

本项目是一个半自动 AI 信息日报工具。

它每天先用本地脚本采集 GitHub、Hacker News、Hugging Face、官方博客、AI 新闻媒体和大厂 AI 博客等公开信号，生成原始材料。随后你在 Codex 里触发分析，由 Codex 负责筛选、总结、打分并写成本地 Markdown/HTML 报告。

arXiv 客户端已经实现，但当前网络环境下 arXiv API 容易超时，所以默认关闭。需要时可以在 `config/sources.yaml` 里把 `arxiv.enabled` 改成 `true`。

## 关注方向

- AI Agent
- RAG / 知识库
- LLM 应用开发
- AI 编程
- 数据工程 / 爬虫 / 数据抽取

关键词配置在 `config/topics.yaml`。

## 每日采集

```powershell
python scripts/collect_daily.py
```

指定日期：

```powershell
python scripts/collect_daily.py --date 2026-06-03
```

采集结果会写入：

```text
data/raw/YYYY-MM-DD.json
data/digests/YYYY-MM-DD-brief.md
data/seen/links.json
```

某个来源失败时，脚本不会中断；失败状态会记录在 raw JSON 的 `source_runs` 里。

GitHub 默认采集 `https://github.com/trending?since=daily`。为了减少低质量噪声，`config/sources.yaml` 里的默认规则是：

- 总 stars >= 1000 的项目保留
- 总 stars 较低但今日新增 stars >= 100 的项目保留
- 总 stars 和今日新增 stars 都低的项目默认不进入 raw 结果

## 让 Codex 生成日报

采集完成后，在 Codex 里说：

```text
按 prompts/daily_report.md 生成今天 AI 日报
```

Codex 会读取当天的 raw 和 brief 文件，输出：

```text
reports/YYYY-MM-DD.md
reports/YYYY-MM-DD.html
```

日报建议包含：

- 今日结论
- 今日大事
- 开源项目精选
- 数据 / 爬虫 / ingestion
- AI 圈动态
- 项目雷达评分
- 可行动清单
- 原始来源索引

日报生成规则固化在 `prompts/daily_report.md`，包括：

- 今日大事筛选
- GitHub stars / stars_today 过滤
- 数据 / 爬虫 / ingestion 分类
- OpenAI / Codex / ChatGPT 发布提级规则
- 输出结构和验证清单

## 渲染 HTML

如果你已经有 Markdown 报告，可以手动渲染：

```powershell
python scripts/render_html.py reports/2026-06-03.md
```

或者指定输出文件：

```powershell
python scripts/render_html.py reports/2026-06-03.md reports/2026-06-03.html
```

## 生成周报上下文

周报会复用已有日报和原始采集数据，不会重新联网采集。默认生成结束日期所在周之前的完整自然周，也就是上周一到上周日。

```powershell
python scripts/build_weekly_context.py --end-date 2026-06-08
```

输出：

```text
data/weekly/2026-06-01_to_2026-06-07-context.md
```

随后在 Codex 里说：

```text
按 prompts/weekly_report.md 生成本周 AI 周报
```

Codex 会输出：

```text
reports/weekly/2026-06-01_to_2026-06-07.md
reports/weekly/2026-06-01_to_2026-06-07.html
```

周报重点不是拼接七份日报，而是分析一周趋势，尤其是 Agent 发展方向。需要优先捕捉 prompt、skills、MCP、harness、runtime、sandbox、memory、eval、安全、观测和成本治理等早期工程信号。

如果你确实想做滚动窗口，可以显式传入天数：

```powershell
python scripts/build_weekly_context.py --end-date 2026-06-08 --days 7
```

## 半自动计划任务

你可以用 Windows 任务计划程序每天固定时间运行：

```powershell
python C:\Users\tangruihong\Desktop\zixun\scripts\collect_daily.py
```

工作目录建议设置为：

```text
C:\Users\tangruihong\Desktop\zixun
```

这样每天会自动准备材料。你打开 Codex 后，只需要让它生成当天日报。

## 测试

```powershell
python -m unittest discover -s tests -v
```

测试覆盖：

- 配置读取
- 采集项模型和去重
- 来源失败隔离
- GitHub / Hacker News / arXiv 解析
- Markdown 到 HTML 渲染
- 周报上下文生成
