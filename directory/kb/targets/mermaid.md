---
name: Markdown (Mermaid)
slug: mermaid
kind: markdown
renders_in: [GitHub, GitLab, Obsidian, VS Code, Notion, Azure DevOps Wiki, Docusaurus, MkDocs Material]
version_checked: "13.0.0 (2026-12-16), mermaid-cli 12.2.0 (2026-11-02); GitHub 12.3.0 (seen 2026-12-22); portable floor 11.13 (Obsidian before 1.15, GitLab before 19.4)"
last_verified: 2026-12-22
renderer: mmdc
tested:
  - Windows 2026-09-18: build and render to SVG/PNG through npx mermaid-cli; blocks placed in a real README
  - Windows 2026-12-22: 11 built charts and the 18 blocks of this knowledge base drawn with Mermaid 11.13.0, 12.3.0, 13.0.0 and Pele 1.13.0 in headless Chrome, light and dark
sources: [https://mermaid.js.org/syntax/xyChart.html, https://mermaid.js.org/syntax/pie.html, https://mermaid.js.org/syntax/sankey.html, https://mermaid.js.org/syntax/radar.html, https://mermaid.js.org/syntax/quadrantChart.html, https://mermaid.js.org/syntax/treemap.html, https://github.com/orgs/community/discussions/70672, https://obsidian.md/changelog/2026-05-28-desktop-v1.13.0/, https://docs.gitlab.com/releases/19/gitlab-19-0-released/, https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4011.8.0, https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4011.13.0, https://mermaid.js.org/syntax/venn.html]
---

# Markdown (Mermaid)

The only chart syntax that renders inside a plain markdown file on GitHub, GitLab, Obsidian, Notion and most doc sites. Use it when the chart must live in the text and the type is one Mermaid draws; otherwise render an image (vega-lite target) and link it.

## What it can draw

| chart | support | note |
|---|---|---|
| line, multi-line, step | native | `xychart` line series; step is approximated by a line |
| bar / column | native | `xychart` bar from zero up. Negative bars are wrong before 13: they rise from the bottom of the plot like positive ones (seen on 11.13.0, 12.0.0, 12.3.0 and 12.4.1). Several bar series are drawn over each other, so grouped bars are `approx` at best; Pele puts them side by side |
| area, stacked-bar, scatter, histogram, boxplot, heatmap, bubble, dumbbell | none | not in Mermaid; use an image |
| table | native | a Markdown table, not a diagram: `cw.py build --chart table --target markdown` |
| pie | native | `pie showData`; slices in input order; of two slices with one name only the first is drawn, so add rows up first |
| donut | native (11.16+) | `pie` with `donutHole` from 0 to 0.9; a plain pie on older hosts |
| sankey, alluvial | native | `sankey-beta`, CSV rows `source,target,value`; still marked experimental |
| radar | native | `radar-beta` since 11.6 |
| quadrant | native | `quadrantChart`, points normalised to 0..1 |
| treemap | native (11.8+) | `treemap-beta`, added in 11.8.0, so the 11.13 floor has it; drawn on 11.13.0, 12.3.0, 13.0.0 and Pele 1.13.0 |
| gantt, timeline, gitgraph, mindmap, kanban | native | diagram types, stable in 11.x |
| venn | native (11.13+) | `venn-beta`, added in 11.13.0 (the docs say 11.12.3+), so the 11.13 floor has it; drawn on 11.13.0, 12.3.0, 13.0.0 and Pele 1.13.0 |
| wardley | native (11.14+) | GitHub's 12.3.0 has it, Obsidian before 1.15 (11.13) does not |
| use case, agentflow | native (12.0+) | within GitHub's 12.3.0 since 2026-12, not in GitLab before 19.5; Pele in Obsidian 1.15 claims every Mermaid 12.1.0 built-in type, untested |

## Syntax essentials

```mermaid
xychart
    title "Price over time"
    x-axis [Jan, Feb, Mar, Apr]
    y-axis "USD" 0 --> 120
    line "2026" [100, 104, 101, 110]
    bar "Volume" [40, 55, 70, 62]
```

- `xychart-beta` is what `cw.py build` writes: every version takes it, `xychart` without the suffix works from 11.12 at the latest. Name every series (`line "2026" [...]`): names are read since 10.6 and draw a legend from 11.17.0 (2026-08-19) on; for older hosts say in the caption which line is which.
- Write numbers in plain digits: `1.2e+06` is a syntax error.
- The default first colour (`#ECECFF`) has a contrast of 1.17:1 on white, so the first series can hardly be seen. `cw.py build` sets five colours that stand on white and on GitHub's dark page: `%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#2a7ddf,#d55e00,#009e73,#cc79a7,#f31659"}}}}%%`.
- Values on bars: `"xyChart": {"showDataLabel": true}` in the same directive (drawn on 11.13.0), or `cw.py build ... --flag showData`.
- x-axis: category list `[a, b]` or numeric range `0 --> 10`; y-axis numeric only, optional range. `xychart horizontal` flips it.
- Point labels since 11.16: `line [1.5 "label", 2.3]`.
- `pie showData` prints values; `"Label" : value` per slice; a hole with `%%{init: {"pie": {"donutHole": 0.5}}}%%`.
- Titles of `pie`, `quadrantChart` and `radar-beta` go without quotes: quotes are drawn. `xychart` titles need them.
- `sankey-beta` takes raw CSV lines, no indentation, quote labels containing commas.
- `radar-beta`: `axis a[Label], b[Label]` then `curve name[Label]{v1, v2}`; optional `max 100`.
- `quadrantChart`: `x-axis Low --> High`, `quadrant-1 Text`, points `Name: [0.3, 0.6]`, both from 0 to 1; a name with a colon needs quotes.
- Theme and size: a leading `%%{init: {"theme": "neutral"}}%%` directive; `config: xyChart: width/height` in a frontmatter block on 11.x.

## Limits

- No scatter, histogram, box plot, heatmap, area, stacked or grouped bars, dual axis, log scale, error bars, per-point colour, and no gap for a missing value (`cw.py build` writes 0 and says so).
- Host versions, read on 2026-12-22. GitHub: 12.3.0, from the script its own viewer loads. GitLab, from the `package.json` of each release: 19.0 to 19.3 have 11.13.0, 19.4 has 11.16.1, 19.5 has 11.16.1 and 12.0.0, 19.6 has 12.3.0, 19.7 has 12.4.1. Obsidian: 11.13 before 1.15; since 1.15 (public 2026-11-02) its own renderer Pele, whose 1.13.0 draws every chart type here, named series included. Azure DevOps: a limited subset. A self-hosted GitLab or an old Obsidian may still lack anything newer than 11.13. When the host is unknown, stay on the 11.13 floor: xychart(-beta), pie, quadrant, sankey-beta, radar-beta, timeline, gantt, gitGraph, mindmap, kanban, packet, block, architecture.
- Confluence has no native Mermaid (marketplace apps only). Word and Google Docs never render it: use an image.
- Long category lists overflow: keep x categories under about 12 or switch to an image.

## Render

- In place: the host renders the fenced block. Nothing to run.
- To an image: `python scripts/cw.py render --target mermaid --in chart.md --out chart.svg` (uses `mmdc` if installed, else `npx @mermaid-js/mermaid-cli`, which needs Node 22.12+ and downloads a headless Chromium on first run). Or paste into https://mermaid.live and export. Kroki (`https://kroki.io/mermaid/svg/<deflate+base64url>`) renders without a local install.
- `mermaid.parse()` in Node validates syntax before publishing; the CLI does the same implicitly.
- Mermaid 13.0.0 (2026-12-16) is a rewrite on a DOM-free core: parse, layout and render to SVG or ASCII text run in plain Node with no browser, so `npx mermaid@13` could replace the Chromium download of mermaid-cli. Its command is `npx mermaid@13 render chart.mmd` (`--format ascii` for text). Its changelog lists `xychart-beta`, `pie`, `quadrantChart`, `radar-beta` and `treemap-beta` as still accepted; sankey has no text output, and the differences from v12 are in its MIGRATION.md. Untested here (R-20261218-1, R-20261221-1); hosts lag, so keep emitting the 11.13-floor syntax.
- A web page of your own that loads `mermaid` from a CDN without a version now gets 13: name the major. Installed from npm, 13 no longer draws on page load by itself (`startOnLoad` is false there), so call `mermaid.run()`.

## Notes

- 2026-12-22: host versions read from the hosts themselves, and every type drawn. Corrected: the legend of named series came with 11.17.0, not 11.16; a pie has had a hole since 11.16.0; negative bars are drawn upwards before 13 (chartwright R-20261222-2).
- 2026-09-17: created from the 2026-09-17 library research (Mermaid 12.0.0 released 2026-09-10 with ELK default, treemap, venn, use case, agentflow). `cw.py build --target mermaid` emits `xychart-beta`; `--flag namedSeries` writes `xychart` and names a single series too.
- 2026-11-06: Obsidian 1.15 is public and draws with Pele; floor kept at 11.13 until older installs age out (chartwright R-20261106-1).
- 2026-10-17: corrected the version table from the release notes: treemap arrived in 11.8.0, venn-beta in 11.13.0 and wardley in 11.14.0, not in 12.0; 12.0 added only use case and agentflow (chartwright-curate R-20261017-1).
