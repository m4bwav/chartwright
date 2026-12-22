---
name: Markdown (Mermaid)
slug: mermaid
kind: markdown
renders_in: [GitHub, GitLab, Obsidian, VS Code, Notion, Azure DevOps Wiki, Docusaurus, MkDocs Material]
version_checked: "13.0.0 (2026-12-16), mermaid-cli 12.2.0 (2026-11-02); portable floor 11.13 (Obsidian before 1.15)"
last_verified: 2026-10-17
renderer: mmdc
tested:
  - Windows 2026-09-18: build and render to SVG/PNG through npx mermaid-cli; blocks placed in a real README
sources: [https://mermaid.js.org/syntax/xyChart.html, https://mermaid.js.org/syntax/pie.html, https://mermaid.js.org/syntax/sankey.html, https://mermaid.js.org/syntax/radar.html, https://mermaid.js.org/syntax/quadrantChart.html, https://mermaid.js.org/syntax/treemap.html, https://github.com/orgs/community/discussions/70672, https://obsidian.md/changelog/2026-05-28-desktop-v1.13.0/, https://docs.gitlab.com/releases/19/gitlab-19-0-released/, https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4011.8.0, https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4011.13.0, https://mermaid.js.org/syntax/venn.html]
---

# Markdown (Mermaid)

The only chart syntax that renders inside a plain markdown file on GitHub, GitLab, Obsidian, Notion and most doc sites. Use it when the chart must live in the text and the type is one Mermaid draws; otherwise render an image (vega-lite target) and link it.

## What it can draw

| chart | support | note |
|---|---|---|
| line, multi-line, step | native | `xychart` line series; step is approximated by a line |
| bar / column | native | `xychart` bar; several bar series overlap rather than group (issue #5292), so grouped bars are `approx` at best |
| area, stacked-bar, scatter, histogram, boxplot, heatmap, bubble, dumbbell | none | not in Mermaid; use an image |
| table | native | a Markdown table, not a diagram: `cw.py build --chart table --target markdown` |
| pie | native | `pie showData`; no donut hole, no custom order beyond input order |
| donut | approx | rendered as a pie |
| sankey, alluvial | native | `sankey-beta`, CSV rows `source,target,value`; still marked experimental |
| radar | native | `radar-beta` since 11.6 |
| quadrant | native | `quadrantChart`, points normalised to 0..1 |
| treemap | native (11.8+) | `treemap-beta`, added in 11.8.0, so it is above the 11.13 floor (GitHub 11.16.1, Obsidian before 1.15 on 11.13); not tested on those hosts |
| gantt, timeline, gitgraph, mindmap, kanban | native | diagram types, stable in 11.x |
| venn | native (11.13+) | `venn-beta`, added in 11.13.0 (the docs say 11.12.3+); above the 11.13 floor; not tested on hosts |
| wardley | native (11.14+) | within GitHub's 11.16.1, above the 11.13 of Obsidian before 1.15 |
| use case, agentflow | native (12.0 only) | too new for GitHub as of 2026-11; Pele in Obsidian 1.15 claims every Mermaid 12.1.0 built-in type, untested |

## Syntax essentials

```mermaid
xychart
    title "Price over time"
    x-axis [Jan, Feb, Mar, Apr]
    y-axis "USD" 0 --> 120
    line "2026" [100, 104, 101, 110]
    bar "Volume" [40, 55, 70, 62]
```

- `xychart` (11.16+; `xychart-beta` still accepted and is what `cw.py build` emits for the widest host support). Named series (`line "2026" [...]`) give a legend on 11.16+; unnamed series have no legend, so state the series order in a comment or caption.
- x-axis: category list `[a, b]` or numeric range `0 --> 10`; y-axis numeric only, optional range. `xychart horizontal` flips it.
- Point labels since 11.16: `line [1.5 "label", 2.3]`.
- `pie showData` prints values; `"Label" : value` per slice.
- `sankey-beta` takes raw CSV lines, no indentation, quote labels containing commas.
- `radar-beta`: `axis a[Label], b[Label]` then `curve name[Label]{v1, v2}`; optional `max 100`.
- `quadrantChart`: `x-axis Low --> High`, `quadrant-1 Text`, points `Name: [0.3, 0.6]`.
- Theme and size: a leading `%%{init: {"theme": "neutral"}}%%` directive; `config: xyChart: width/height` in a frontmatter block on 11.x.

## Limits

- No scatter, histogram, box plot, heatmap, area, stacked or grouped bars, dual axis, log scale, error bars, per-point colour.
- Host version lag: GitHub ran 11.16.1 in 2026-08, Obsidian 11.13 before 1.15 (1.15, public 2026-11-02, draws with Pele instead, Mermaid 12.1.0 syntax, `xychart-beta` named series untested), GitLab 11 since 19.0 (2026-05), Azure DevOps a limited subset. Anything marked 12.0 or `-beta` newer than 11.13 may not render for the reader. When the host is unknown, stay on the 11.13 floor: xychart(-beta), pie, quadrant, sankey-beta, radar-beta, timeline, gantt, gitGraph, mindmap, kanban, packet, block, architecture.
- Confluence has no native Mermaid (marketplace apps only). Word and Google Docs never render it: use an image.
- Long category lists overflow: keep x categories under about 12 or switch to an image.

## Render

- In place: the host renders the fenced block. Nothing to run.
- To an image: `python scripts/cw.py render --target mermaid --in chart.md --out chart.svg` (uses `mmdc` if installed, else `npx @mermaid-js/mermaid-cli`, which needs Node 22.12+ and downloads a headless Chromium on first run). Or paste into https://mermaid.live and export. Kroki (`https://kroki.io/mermaid/svg/<deflate+base64url>`) renders without a local install.
- `mermaid.parse()` in Node validates syntax before publishing; the CLI does the same implicitly.
- Mermaid 13.0.0 (2026-12-16) is a rewrite on a DOM-free core: parse, layout and render to SVG or ASCII text run in plain Node with no browser, so `npx mermaid@13` could replace the Chromium download of mermaid-cli. Its command is `npx mermaid@13 render chart.mmd` (`--format ascii` for text). Its changelog lists `xychart-beta`, `pie`, `quadrantChart`, `radar-beta` and `treemap-beta` as still accepted; sankey has no text output, and the differences from v12 are in its MIGRATION.md. Untested here (R-20261218-1, R-20261221-1); hosts lag, so keep emitting the 11.13-floor syntax.
- A web page of your own that loads `mermaid` from a CDN without a version now gets 13: name the major. Installed from npm, 13 no longer draws on page load by itself (`startOnLoad` is false there), so call `mermaid.run()`.

## Notes

- 2026-09-17: created from the 2026-09-17 library research (Mermaid 12.0.0 released 2026-09-10 with ELK default, treemap, venn, use case, agentflow). `cw.py build --target mermaid` emits `xychart-beta` and unnamed series for maximum host compatibility; add `--flag namedSeries` for `xychart` with named series and a legend when the host is 11.16+.
- 2026-11-06: Obsidian 1.15 is public and draws with Pele; floor kept at 11.13 until older installs age out (chartwright R-20261106-1).
- 2026-10-17: corrected the version table from the release notes: treemap arrived in 11.8.0, venn-beta in 11.13.0 and wardley in 11.14.0, not in 12.0; 12.0 added only use case and agentflow (chartwright-curate R-20261017-1).
