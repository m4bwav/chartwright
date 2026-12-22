---
name: chartwright
description: "Builds a chart or graph from data in the place it will be read, choosing from about 80 chart types. Renders to Markdown (Mermaid), web pages (Vega-Lite, ECharts, Plotly, Chart.js), PNG or SVG for Word, Google Docs, Slack or slides, editable PowerPoint charts, image URLs and terminal sparklines. Use when the user asks to chart, graph, plot or visualize data ('bar chart of sales by region', 'line graph of price over time', 'visualize this CSV', 'show this as a', 'make a figure', 'diagram of the numbers'), names a histogram, heatmap, sankey, treemap, sparkline or dashboard, asks which chart fits a question ('how to show signup drop-off'), or wants charts added to a report, README, slide or artifact. Also for 'refresh chartwright' and 'is chartwright stale'. Styling comes from the dataviz skill when present. Not for editing the knowledge base (that is chartwright-curate), codebase graphs (graphify) or data-free diagrams such as flowcharts or sequence diagrams."
---

# chartwright

Outcome: the requested chart exists in the target medium, chosen by the knowledge base's rules, renders without error, and its source (spec or script) is saved beside it.

Plugin root: two levels above this file. `CW` = `python "<plugin root>/scripts/cw.py"` (`python3` on macOS/Linux; launchers `scripts/cw.ps1`, `scripts/cw.sh`). Knowledge base: `<plugin root>/kb/`. Read a reference file only when its step is reached.

## Step 0: freshness (every use, one read)

Read `evergreen.json` next to this file. If `verify_at_use` is true, re-check the listed `volatile_claims` before relying on them. If `contradiction` is set or today is on or after `next_due`, tell the user in one line, do the task with the current content, then run the refresh (`evergreen-refresh`) in the same session. If `tests.failing` is non-empty, say so in one line and run `evergreen-tune` after the task. Never block the task on a refresh unless the task depends on the stale claim.

## Step 1: classify

- Named chart (type and fields given): confirm it is not a misuse with `CW show <slug> --section not`, then Step 3.
- Question (data or message described, no type): Step 2.
- Document ("add charts to", "illustrate", a file or artifact open): read [references/document-charts.md](references/document-charts.md), plan one chart per claim worth showing, then Step 2 per chart.

Data: a CSV, a table, numbers in prose (write them to a small CSV beside the output first), or an artifact's data. No data at all: say so and offer a labelled schematic.

## Step 2: pick

1. Read `kb/INDEX.md` once per session. Never read the whole `kb/charts/` folder.
2. `CW data file.csv` for column kinds, a shape guess and `warnings` (blank strings, mixed types, bad dates, duplicate keys, fallback values such as a run of zeros, rows dated after today, values that look interpolated or projected). Fix them in a cleaning script saved beside the chart, addressing rows by key, never by position (Dale 2016 ch. 9).
3. `CW pick --question "<user's words>" --shape <shape> [--series N] [--categories N] [--target <t>] --json`: top three with reasons and warnings.
4. `CW show <slug> --section when not substitutes` for the top pick (and the runner-up when close). A matching "when not" means take the substitute.
5. Judgment rules: `kb/rules/selection.md` (message first, position over area over colour, series caps, no dual axes, no 3D). A user-named misuse is built as asked with a one-line note, unless it would mislead (truncated bar axis, 15-slice pie): say so first.
6. No match or unknown type: hand over to `chartwright-curate`, then continue.

## Step 3 to 5: target, build, verify

Before building, check the target's `tested:` status against the user's platform; if untested there, say so and ask before continuing (rule in `references/build-and-verify.md`, section "Untested targets and platforms").

Read [references/build-and-verify.md](references/build-and-verify.md) (target table, builder coverage per target, column roles for composed charts, styling via the `dataviz` skill, render commands, placement). In short: `CW build --chart <slug> --target <t> --data file.csv --x <col> --y <col> [--series <col>] [--title "<claim>"] [--source "<who, year>"] --out <file>`, then `CW render ...`, look at the output, place it, save the source beside it. A build that fails to render is not done. A table is a chart type too (`--chart table` for markdown, html and terminal), and a Markdown file whose tables you wrote goes through `CW lint FILE.md --fix`. If the user already runs Microsoft's Flint MCP server (`microsoft/flint-chart`) and wants its themes, pick the type here first, then hand Flint the spec; it compiles to Vega-Lite, ECharts, Chart.js, Plotly, Excel or a hosted Image-Charts URL, and since 1.0 its MCP server also returns PNG or SVG, but it has no Mermaid, Markdown or PowerPoint target.

## Step 6: report and learn

Report in one to three lines: chart type and the rule that picked it, target, file or block written, render evidence. If the request needed research, a new type or target, or a correction, run `chartwright-curate` after delivering. A general chart preference ("never pies") goes to `LEARNINGS.md` now. When the user says a chart does not work, name the failed level before changing type: wrong question, wrong data or task shown, encoding, or speed (Munzner 2014 ch. 4); a new chart type cannot fix a wrong question.

## While working: capture learnings

If the user corrects you, the same error happens twice, a workaround is found, or an environment fact is discovered, write it to `LEARNINGS.md` now (check existing entries first: add, update, retire, or nothing). If a learning proves a claim above wrong, fix it here, log it in `CHANGELOG.md`, and set `contradiction` in `evergreen.json`. A learning about one chart type also goes into that chart's `## Notes` (`CW note <slug> "<text>"`).

## Maintenance

This skill is evergreen (topic: chart type selection evidence and the chart menus, syntax and versions of Mermaid, Vega-Lite, ECharts, Plotly, Chart.js, matplotlib and python-pptx; how agents choose and build charts; tier `fast`, currently every 6 days, next due 2026-11-10). Files: `evergreen.json` (state), [RESEARCH.md](RESEARCH.md), [CHANGELOG.md](CHANGELOG.md), [LEARNINGS.md](LEARNINGS.md), [TESTS.md](TESTS.md) and `evals/evals.json`; references in `references/`. Protocol: the installed evergreen plugin (`protocol: "plugin"` in evergreen.json). Refresh with `evergreen-refresh`; test with `evergreen-test`; fix a failure with `evergreen-tune`; audit with `evergreen-audit`.
