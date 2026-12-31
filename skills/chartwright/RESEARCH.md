# Research: chartwright

Findings that back [SKILL.md](SKILL.md). Changes they caused are logged in [CHANGELOG.md](CHANGELOG.md); procedural lessons live in [LEARNINGS.md](LEARNINGS.md); test runs and their evidence in [TESTS.md](TESTS.md); schedule and state in `evergreen.json`. Protocol: the evergreen plugin's `protocol/PROTOCOL.md`. Full research notes: `../../ai-docs/research/`.

Topic: chart type selection evidence and the chart menus, syntax and versions of Mermaid, Vega-Lite, Plotly, Chart.js and matplotlib; how agents choose and build charts. Tier `fast`. Last refresh and schedule in `evergreen.json`.

## Current understanding

- Chart selection: the message picks the family (FT Visual Vocabulary's nine, plus hierarchy, relationship, single-value, table); within a family, prefer position and length encodings over angle, area and colour (Cleveland and McGill 1984; Heer and Bostock 2010). Pies are fine up to about 5 slices for part-to-whole "majority" questions (Skau and Kosara 2016). Layout decides which comparison is easy; annotate the intended one (Franconeri et al. 2021). Settled.
- Caps: about 5 lines, 3 grouped series, 4 stacked segments, 8 categorical hues; beyond, small multiples or a table. Practitioner consensus (Datawrapper, FT, dataviz skill). Settled.
- Hosts of Mermaid (read from the hosts on 2026-12-22): GitHub 12.3.0; GitLab 11.13.0 in 19.0 to 19.3, 11.16.1 in 19.4, 12.3.0 in 19.6, 12.4.1 in 19.7; Obsidian its own Pele since 1.15, 11.13 before. The floor for an unknown host stays 11.13. Named series draw a legend from 11.17.0 on, a pie takes a hole from 11.16.0 on, and negative bars are right only from 13.0.0 on. Moving. This line replaces the host versions in the next one.
- Targets (2026-09-17, rechecked 2026-10-23): Mermaid 12.2.0 (2026-10-13; 12.0.0 on 2026-09-10 added use case, agentflow and ELK default; treemap dates from 11.8, venn-beta from 11.13 and wardley from 11.14, corrected 2026-10-17 by chartwright-curate:R-20261017-1; 12.1 adds ELK feedback-edge routing, packet `bitOrder`, and error diagrams that print the real parse error; 12.2 adds opt-in mindmap `colorBy: depth` and layout fixes, no chart change); mermaid-cli 12.2.0 (2026-11-02) is the newest CLI and cw.py still pins 12.0.0 (corrected 2026-12-21); hosts lag (GitHub 11.16.1, GitLab 11.16.1, Obsidian 1.15 through Pele with Mermaid 12.1.0 syntax, Obsidian before 1.15 on 11.13), so the portable floor stays 11.13 while older Obsidian installs last and `xychart-beta`. Obsidian 1.15.0 (Catalyst early access, 2026-10-22) drops Mermaid for its own renderer Pele, which targets Mermaid 12.1.0 syntax; once 1.15 is public GitHub becomes the floor, though Pele's xychart and named-series support is unconfirmed. Vega-Lite 6.5.0 (2026-10-08: exponential moving average transform, tooltip field filter, facet and normalized-stack fixes) with vl-convert 1.9.0.post1 (2.0.0rc7 in preview) is the best headless image path. plotly.js 4.3.0 (2026-11-10: `domainpad` pixel gap inside axis domains for steady subplot spacing, tickprefix/ticksuffix on `tickvals` fixed, a prototype-pollution fix; 4.2.0 on 2026-10-29 added legend `itemheight` and ternary spikelines) / plotly.py 7.1.0 (2026-08/09 majors; mapbox traces removed; kaleido 1.5.0 still needs Chrome and dropped Python 3.8). Chart.js 4.6.1 (4.6.0 and 4.6.1 on 2026-10-22: pie and doughnut spacing, scale-title stroke, integer canvas sizes; no v5 in sight); cw.py loads `chart.js@4`, so it floats to 4.6. ECharts 6.1.0 (2026-05) is the strongest candidate for a sixth target (chord, beeswarm native, SSR). matplotlib 3.11.2. Moving.
- Agent practice: generated Vega-Lite specs fail far less than generated code (VegaChat 2026, arXiv 2601.15385: 0% vs 30.6% visualization errors); antvis/mcp-server-chart (4.4k stars, 26 tools) and antvis/chart-visualization-skills are the most used agent chart tools but render remotely and cost 5 to 8k tokens of schema per session; Anthropic's bundled `dataviz` skill covers palette and marks, not type selection. Microsoft's Flint (microsoft/flint-chart, MIT, 1.0.1 on 2026-10-21, which added interactions, an Image-Charts backend and PNG/SVG from the MCP server) is now a standalone library and MCP server: the agent writes a roughly 10-line semantic spec and a deterministic compiler emits Vega-Lite, ECharts, Chart.js, Plotly or native Excel charts with themes; it chooses no chart type from evidence and has no Markdown or PowerPoint target. Vendors now ship their own servers too: ApexCharts' official `apexcharts-mcp` (in the MCP registry since 2026-10-07; npm downloads in the week to 2026-10-22: antvis 2.2k, Flint 1.6k, apexcharts-mcp 0.5k after a launch spike) generates and validates ApexCharts configs only. A CLI plus skill is the token-efficient shape. Contested only in that MCP servers keep growing.
- Token savings: read a compact index, pass data by file reference (a thousand inline rows costs 6 to 10k tokens), template plus parameters over code generation, validate specs mechanically before any retry. Settled.

## Open questions

- Answered 2026-12-22 (R-20261222-2): GitHub runs Mermaid 12.3.0 and Obsidian's Pele draws named series; the builder names every series. The question was: which Mermaid version GitHub and Obsidian run after 2026-10 (decides when named xychart series can be emitted by default; treemap and venn are already within the 11.13 floor, chartwright-curate:R-20261017-1). On 2026-10-23: GitHub still has no public note of an upgrade; Obsidian 1.15.0 Catalyst (2026-10-22) replaces Mermaid with Pele (Mermaid 12.1.0 syntax), public date unknown; GitLab at 11.16.1.
- Whether Mermaid 13's Node renderer (`mermaid@13`, no browser) can replace mermaid-cli in `cw.py render` and give a cheap parse check; and when GitHub moves past 11.x.
- Whether Chart.js 5 ships. Partly settled 2026-10-23: 4.6.0 and 4.6.1 shipped 2026-10-22, so the project is maintained and chartjs stays a first-class target; no v5 sign.
- vl-convert 2.0 stable date (its `serve` mode could replace per-call rendering). Still 2.0.0rc7 (2026-09-14) on 2026-10-23.
- Whether Flint grows a Markdown or image-file target, or publishes measured gains over direct Vega-Lite generation (arXiv 2607.20775); either would raise it from a pointer to a candidate backend. Partly answered 2026-10-23: 1.0 adds PNG/SVG and Image-Charts URLs; still no Markdown target and no measured gains.
- Does Pele (obsidianmd/pele, npm `pele` 1.9.0, MIT, zero dependencies, sync `render(text)` to SVG) run headless in Node, and is it close enough to Mermaid to serve as a browserless parse or preview check, or as the Obsidian-faithful render once 1.15 is public?

## Search plan

Subject:

- `mermaid release notes <month year>`, `mermaid.js.org/syntax/xyChart.html` (named series, legends), `site:github.com/orgs/community/discussions mermaid version`
- `vega-lite release`, `vl-convert release`, `plotly.js release notes`, `chart.js release`, `apache echarts release`, `matplotlib release`
- `"which chart" guide site:datawrapper.de <year>`, `"visual vocabulary" update`, `data visualization perception study <year>`
- Host versions, straight from the hosts: the page of any Markdown file with a Mermaid block on github.com loads `viewscreen.githubusercontent.com/markdown/mermaid`, whose script names its version (`version:"12.3.0"`); GitLab: `package.json` of the tag `v19.N.0-ee` at https://gitlab.com/gitlab-org/gitlab
- Vendor forums (announcements first, then known issues since `last_checked`): Mermaid GitHub Discussions https://github.com/mermaid-js/mermaid/discussions (gh api graphql, newest first); GitHub host changes https://github.com/orgs/community/discussions and https://github.blog/changelog/ (use its search for "mermaid"; the `/label/mermaid` page is a 404); Obsidian https://obsidian.md/changelog/ (the index, which carried the 1.15 Pele change) and https://forum.obsidian.md; Pele https://github.com/obsidianmd/pele releases and npm `pele`; Plotly https://community.plotly.com (`/latest.json?order=created`; the announcements category slug moved, so filter titles for "release"); Chart.js https://github.com/chartjs/Chart.js/discussions; Vega https://github.com/vega/vega-lite/discussions; ECharts https://github.com/apache/echarts/discussions

Tooling:

- `path:SKILL.md chart OR visualization` on GitHub code search sorted by recently updated; `npx skills find chart`; skills.sh weekly installs for "chart", "dataviz", "visualization"
- `https://registry.modelcontextprotocol.io/v0/servers?search=chart` (sort by `publishedAt`; most rows are noise such as charter-boat sites); npm weekly downloads `https://api.npmjs.org/downloads/point/last-week/<pkg>` for `@antv/mcp-server-chart`, `flint-chart-mcp`, `apexcharts-mcp`; `antvis/mcp-server-chart` releases; `microsoft/flint-chart` releases; `quickchart` releases
- `anthropics/claude-plugins-official` and `anthropics/skills` for chart or dataviz changes

Practice:

- `"claude code" OR codex OR cursor "chart" "vega-lite" OR mermaid workflow <year>`; hn.algolia.com `llm chart generation`
- `site:arxiv.org LLM chart generation OR visualization recommendation <year>` (Data Formulator, LIDA, VegaChat, Draco follow-ups)

Testing:

- arXiv listing search with a date filter (web search returns old papers), `site:arxiv.org chart generation benchmark <year>` (nvBench 2.0, VisEval, ChartMimic, Chart2Code), `vega-lite schema validation`, `mermaid.parse` validation
- `path:SKILL.md chart evals` on GitHub

Best sources: mermaid.js.org and the mermaid GitHub releases; vega.github.io and vega/vl-convert releases; plotly changelogs; chartjs.org; echarts.apache.org; matplotlib release notes; datawrapper.de/blog; eagereyes.org; the papers listed in `kb/rules/evidence.md`. Fastest version check: `npm view <pkg> time --json` and the PyPI JSON API (`https://pypi.org/pypi/<pkg>/json`) give every release date in one call each; then `gh release view` for the notes of anything new. Noisy: "best chart libraries <year>" listicles, scraped MCP directories, and web searches for "Chart.js 5" (they return Drupal module pages).

## Findings log

### R-20261231-1 · 2026-12-31 · A rate per row, added up over the rows, is no rate
- Summary: Joshua N. Milligan, *Learning Tableau 2022, Fifth Edition* (Packt), ch. 4: a discount share worked out row by row and then added up gives a wrong figure; add up both parts first, then divide. Ch. 5: of a balance written down at many dates only the latest counts for a member. Ryan Sleeper, *Tableau Desktop Pocket Reference* (O'Reilly, 2021), asks of a number whether adding it up would ever make sense. The tools leave it to the reader, and so did ours: `build` summed by default.
- Own check with a known answer: rates of 3,144 counties combined to 51 states, held against the Census Bureau's own state rates. Births per 1,000 (typical 10.6): the sum was off by 588 in the median state, the plain average by 0.59, weighted by population by 0.001. Deaths: 668, 2.06, 0.004. Net migration: 177, 1.96, 0.021. Of the ten highest states the plain average had 5, 8 and 7 right, the weighted one all ten each time.
- How often it stops, unseen: on 368 public tables with 4,388 pairs of a category and a number it stopped for 76 columns. Read by eye, a sum would have been right for 3 (average members of a plan, average daily use of a building). The rules were set on two other draws (215 tables): there "per week" and "per audit" were the false ones, and those now pass or get a note.
- Not tested: whether an agent that is stopped takes `--weight` rather than `--agg mean`.
- Sources: https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv (read 2026-12-31)
- Magnitude: moderate
- Applied: C-20261231-1

### R-20261230-4 · 2026-12-30 · Which series a scatter plot shows is the order of the file
<!-- harvestwright: book chart-bremer-2025 tier - 2026-12-30 -->
- Summary: Bremer, CHART (2025), mini chapter IV (p. 172-173): where shapes overlap, no colour should win because it was drawn last; she multiplies the colours. Tested on 79 public tables with two number columns and a category of 2 to 8 names. Turning the order of the series round changed the share of a series' points that show their own colour by 25 points of 100 or more in 63 of them. Median of that share for the worst series: 0.40 as we drew it, 0.48 with the rarest series on top, 0.59 in mixed order, 0.37 with multiplied colours; over all points 0.67, 0.66, 0.78 and 0.75. So the aim of the book holds and its remedy does not, on scatter plots.
- Held out, 97 tables of another draw and of three government portals, drawn by the builder before and after with the series in both orders; the measure is the largest change in a series' share of the coloured pixels. Over a tenth: matplotlib 60 and now 5, Vega-Lite 50 and now 7. On 15 of them Plotly 13 and now 3, ECharts 13 and now 7 (its markers are half transparent, and mixed colours blur the count). Five of the worst that are left hold 204 to 14,869 points in 19 to 77 places.
- Not tested: whether lines that cross gain from multiplied colours, and what readers make of either.
- Also in the book, on our pages already: labels inside the chart instead of a key, few pictograms, the same value on two channels.
- Track: subject
- Sources: the book; https://github.com/vincentarelbundock/Rdatasets and three government portals as fetched on 2026-12-30
- Magnitude: minor
- Applied: C-20261230-6

### R-20261230-3 · 2026-12-30 · One series in colour, the rest grey
<!-- harvestwright: book good-charts-2023 tier - 2026-12-30 -->
- Summary: Berinato, Good Charts (2023) ch. 5, and the Good Charts Workbook ch. 1 and 4: colour the message, grey the context. Our pages said so, `build` could not. Tested on five draws of 140 public tables each: bar, scatter, line and stacked bar of a category with 3 to 30 names, drawn with and without `--focus` and rendered. The draws found four faults: a year on the axis is a date for Vega and matched no colour, a sort list of 3,396 labels ends Vega with a stack overflow, and two lint rules took grey bars that stand apart for one stack. Last draw, nothing changed after it: 178 charts, the same values with and without, all drawn, 177 with the colour in the picture (the other name has no number), no new lint warning. The palette warnings for colour blindness (52) and for too many colours (26) are gone in them.
- Without the option Vega's ten colours come round again: in 11 of 91 charts with a series the one asked for shared its colour with another.
- Also in the book, not built: a warning for a running total before bars are made of it (ch. 6).
- Track: subject
- Sources: both books; https://github.com/vincentarelbundock/Rdatasets as fetched on 2026-12-30
- Magnitude: minor
- Applied: C-20261230-4

### R-20261230-2 · 2026-12-30 · Missing periods in line charts: what our own builder drew
<!-- harvestwright: book better-data-visualizations tier - 2026-12-30 -->
- Summary: Schwabish, Better Data Visualizations (2021) ch. 5: a chart must not make a series with missing periods look unbroken. Tested on our builder with Chart.js output: line charts of every table with a year, quarter or month column, with and without a series column. A false join is two drawn neighbours whose distance is not the usual step. While building, 98 charts: 19 had false joins, now 2 (years 1950, 1960, 1970, then every year). Held out, 139 charts of two further draws: 52 before, now 22, all with uneven steps, and `build` says so for each. The first draw found that empty rows went to the wrong place in tables with one block per state, the second a crash when one series was regular and another was not; both are repaired, so the numbers of these draws are not fully blind.
- A run counts as regular when at least three steps and two thirds of all steps are the same and the others are multiples of it. Three equal longer steps in a row are a coarser record (every ten years, then every year), not a hole.
- Also in the book, not tested here: draw the difference when the difference is the message; a heavier zero line; two groups when a dumbbell's ends change sides. Its percent against percentage points is no matter of charts.
- Track: subject
- Sources: the book; https://github.com/vincentarelbundock/Rdatasets and three government portals, as fetched on 2026-12-30
- Magnitude: minor
- Applied: C-20261230-3

### R-20261230-1 · 2026-12-30 · Histograms of rounded values: the default bars of four libraries
<!-- harvestwright: book wilkinson-2005-grammar-of-graphics-2e tier - 2026-12-30 -->
- Summary: Wilkinson, The Grammar of Graphics, 2nd ed. (2005) ch. 7.2.4: the usual formulas for the bar width are wrong for values with few distinct steps; find the step first. Tested on numeric columns with at most 5,000 steps, charts built and drawn, bars read back. While building, 68 columns of 76 tables from government portals; false gaps or bars that can hold 1.5 times as many values as another: matplotlib 31, Observable Plot 14, Vega-Lite 6, plotly.js 0 (15 with `nbinsx: 30`). Held out, 194 columns of 60 Rdatasets tables and one police register: 51, 13 and 6 before, 0 after in all three.
- The book takes the smallest distance between two values as the step. That fails on 0, 2, 5; the greatest common divisor of the distances is used.
- Found on the way: Observable Plot leaves out values on or past the last threshold; Vega puts the largest value into the last bar but one when the axis ends on it, and puts a value on an edge into the wrong bar now and then (1 of 194 columns) because it divides.
- Track: subject
- Sources: the book; vega-statistics bin, numpy.histogram_bin_edges, Observable Plot 0.6 and plotly.js 3.0.1 as run on 2026-12-30; https://github.com/vincentarelbundock/Rdatasets
- Magnitude: minor
- Applied: C-20261230-1

### R-20261223-1 · 2026-12-23 · evident-charts: test every colour pair as a colour-blind reader sees it
- Summary: its checker compares every pair of series colours under simulated red-green blindness, and lets a close pair pass when a label, dash or marker says the same thing. Ours compared the hue of the first two colours only, while Vega's default palette has a pair that merges from the 5th category on. Tried on palettes whose makers say which are safe: ColorBrewer, used to set the cut-offs, 44 of 44 unsafe ones named (7 before), 1 of 183 safe ones named wrongly (the same one before); MetBrewer, not used for that, 17 of 32 unsafe ones named (0 before), 1 of 24 safe ones named wrongly (0 before). Not taken: its table checker, which its author removed again after false alarms (0.2.1).
- Track: subject
- Sources: https://github.com/rhiever/evident-charts (Randy Olson, MIT, 0.2.4); Machado, Oliveira and Fernandes 2009, https://doi.org/10.1109/TVCG.2009.113; https://github.com/axismaps/colorbrewer; https://github.com/BlakeRMills/MetBrewer
- Magnitude: minor
- Applied: `cw.py lint` warning `red-green-pair`, kb/rules/evidence.md, references/build-and-verify.md

### R-20261222-3 · 2026-12-22 · economics_plots: forecasts and filled-in rows drawn as data
- Summary: 122 Matplotlib scripts on macroeconomics, searched for how they treat values nobody measured. Seven interpolate between known points and ten extend a series by a growth rate; the animated bar chart draws every month from 1990 to 2024 out of seven known years per country. One CSV holds rows to 2028 with nothing marking them. The CLI could already draw a forecast apart (`--forecast-from`) but did not notice one in the data.
- Track: subject
- Sources: https://github.com/ishandutta2007/economics_plots (MIT, commit 2dd8b606); checked on https://github.com/vincentarelbundock/Rdatasets
- Magnitude: minor
- Applied: `cw.py data` warnings `future-dates` and `filled-in`, SKILL.md step 2

### R-20261222-2 · 2026-12-22 · GitHub draws with Mermaid 12.3.0; what each Mermaid version really draws; the builder checked against known answers
- Summary: one day after R-20261221-1. (1) GitHub's own viewer loads Mermaid 12.3.0 (script last changed 2026-12-21), not 11.16.1. GitLab's package.json per release: 19.0 to 19.3 11.13.0, 19.4 11.16.1, 19.5 11.16.1 and 12.0.0, 19.6 12.3.0, 19.7 12.4.1. (2) Every chart type drawn on 11.13.0, 12.3.0, 12.4.1, 13.0.0 and Pele 1.13.0. Wrong here until now: the legend of named series came with 11.17.0 (2026-08-19), not 11.16; `pie.donutHole` exists since 11.16.0 (2026-06-25); negative bars rise from the bottom like positive ones up to 12.4.1, while kb/charts/diverging-bar.md said they hang below the axis; quotes around the title of pie, quadrant and radar are drawn; the default first colour has a contrast of 1.17:1 on white. Treemap and venn, untested until now, draw on all of them.
- Builder: small files with a known right answer, built for all targets and looked at as pictures (Vega-Lite 20, ECharts 14, Chart.js 15, Plotly 11, Observable Plot 10, matplotlib 11, Excel and PowerPoint files 9 each in LibreOffice 26, PlantUML through Kroki). The chart did not show the data in many places; the list is in C-20261222-2.
- Other releases: plotly.js 4.4.0 (2026-12-22: label placement, Sankey link text, error bars on date axes; no security fix, so the pin stays on the tested 4.3.1); vega-embed 7.5.0 (2026-12-09) and 8.0.0 (2026-12-20: styles built in for a strict content policy, breaking for own menu styles); XlsxWriter 3.3.7. None from vega, vega-lite, mermaid, mermaid-cli, chart.js, echarts, matplotlib, altair, plotly.py, kaleido, vl-convert, flint.
- Tooling: npm downloads 2026-12-15 to 21: @antv/mcp-server-chart 36,900, flint-chart-mcp 2,927, apexcharts-mcp 1,530. New, not adopted: mermaid-lint (MIT), the skills edward-tufte-charts and pressplot. Practice: nothing new. Testing: no chart-generation paper on arXiv since 2026-12-18 in the listing; three abstracts could not be read (429).
- Not reached: vega.github.io/feed.xml (404), observablehq.com/blog/rss.xml (429), plotly.com/blog/rss.xml (404), nightingaledvs.com/feed (403).
- Not proven: Excel and PowerPoint themselves (LibreOffice stood in), and the Google Sheets request (checked against the API reference, not sent).
- Track: subject, tooling, practice, testing
- Sources: https://github.com/mermaid-js/mermaid/releases, https://gitlab.com/gitlab-org/gitlab, https://github.com/obsidianmd/pele, https://github.com/plotly/plotly.js/blob/v4.3.1/src/components/colorscale/scales.js, https://github.com/plotly/plotly.js/releases/tag/v4.4.0, https://github.com/vega/vega-embed/releases, https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/charts, https://plantuml.com/chart-diagram, https://groups.google.com/g/openpyxl-users/c/khC6BTqaH3Y
- Magnitude: 0.5
- Applied: C-20261222-2, C-20261222-3

### R-20261222-1 · 2026-12-22 · Two books: Few 2012 on tables and panels, Rey, Arribas-Bel and Wolf 2023 on classes for map series
- Summary: Few, Show Me the Numbers, 2nd ed. (Analytics Press 2012; ch. 3, 4, 8, 10, 11, app. C and D): when a table beats a graph, crosstab or flat list, white space before fill before rules, order, alignment, decimals, totals, repeated headers; panels with the same scales, the same items and an order by value. Rey, Arribas-Bel and Wolf, Geographic Data Science with Python (CRC 2023; ch. 5): maps in a series share classes cut on the pooled values.
- Checked here: (1) about 3,000 different Markdown tables from working repositories: 620 of 657 number columns not right-aligned; of the rules tried as lint, alignment, a smaller number with fewer decimals than a bigger one (41 hits, about 37 right) and mixed suffixes (8 of 8 right) were kept. Dropped as noise: missing thousands separators (44 hits, nearly all ids), a unit in every cell (51, little gain), more precision than needed (29, ids and ordinary ratios), centred text (20, image galleries), mixed dates (6), totals that do not add up (11 tables with a total, all right), change columns that do not match (14, all false). (2) Classes on 2,703 census tracts: numbers in kb/charts/choropleth.md. (3) GitHub's renderer drops the last cells of a row when a pipe stands in backticks: 42 of the tables, 67 rows. (4) Held out: Markdown from 12 public repositories (10,222 different tables) and 32 public wikis (335). A first look led to three changes: words such as pin, channel and option are labels, equal steps down a column are a scale, and tabs may stand around the pipes. After them 1,344 of 1,877 and 15 of 17 number columns were not right-aligned, and 48 of 55 findings drawn at random were right; five of the seven wrong ones stand on one page of chip registers. GitHub rendered every page of the 12 repositories with a row the lint calls cut: all 208 rows were cut, and none of the other 4,552 rows on those pages lost a cell. After `--fix` GitHub shows 157 of the 208 whole; the other 51 are still reported and need a person. About 24 of 28 `mixed-decimals` and 11 of 14 `mixed-units` findings were right; the usual false alarm is a column that holds a different measure in every row.
- Not built: Few's inflation step (the rule is in selection.md; it needs an index series), the table lens of app. D (bars in columns that share one row order; the table page already allows bars in cells), a trend line check (selection.md already bars fitted lines nobody asked for; Few p. 226 adds that one more month can turn one round).
- Cautions: kramdown, the Markdown of Jekyll and GitHub Pages, needs no escape for a pipe inside backticks and would show the backslash, so `--fix` is for pages GitHub renders. Both are practitioner books. Few gives no measured gain for his table rules, so the layout list on the table page says so.
- Track: subject
- Sources: Few 2012 and Rey et al. 2023 (books, read in full text), https://geographicdata.science/book/notebooks/05_choropleth.html, https://github.github.com/gfm/, https://kramdown.gettalong.org/syntax.html, https://vega.github.io/vega-lite/docs/facet.html
- Magnitude: 0.4
- Applied: C-20261222-1

### R-20261221-1 · 2026-12-21 · Security fixes in Vega 6.4.2 and plotly.js 4.2 and 4.3; Mermaid 13 command and defaults; mermaid-cli 12.2.0 missed
- Summary: Subject: Vega 6.4.1 (2026-12-10) published without its build output, 6.4.2 the same day carries security fixes in vega-functions, 6.4.3 (12-16) fixes blank charts from jsDelivr's `+esm` build; `vega@6` on jsDelivr resolves to 6.4.3, so cw.py's pages have it. cw.py's plotly page was still pinned to 4.1.2, before the MathJax link XSS fix (4.2.0) and the prototype-pollution fix (4.3.0), which the notes of 10-30 and 11-20 called "cw.py unaffected": wrong for a pinned script tag; moved to 4.3.1 and drawn in headless Chrome. Mermaid 13: `npx mermaid@13 render FILE`, `startOnLoad` false from npm and true from the CDN build, plugins must be registered, `xychart-beta` still accepted; early issues include a line holding `direction LR` in a label or comment being dropped from flowcharts (9460). The packaged README still says `latest` is v12, while npm's `latest` is 13.0.0. Correction to R-20261218-1: mermaid-cli 12.2.0 came out on 2026-11-02 (fixes a directory permission check), so cw.py's 12.0.0 pin is one release behind; left for a tested bump. Altair 6.4.0, plotly.py 7.2.0, kaleido 1.5.2. Tooling: flint-chart 1.2.2, apexcharts-mcp 0.16.1; nothing to adopt. Practice: nothing new. Testing: nothing new (arXiv 12-16 to 12-22: no chart paper matched).
- Track: subject, tooling, practice, testing
- Sources: https://github.com/vega/vega/releases/tag/v6.4.1, https://github.com/vega/vega/releases/tag/v6.4.3, https://github.com/plotly/plotly.js/releases, https://github.com/mermaid-js/mermaid/blob/mermaid%4013.0.0/packages/mermaid/CHANGELOG.md, https://cdn.jsdelivr.net/npm/mermaid@13.0.0/README.md, https://github.com/mermaid-js/mermaid/issues/9460, https://github.com/mermaid-js/mermaid-cli/releases/tag/12.2.0, https://registry.npmjs.org, https://pypi.org
- Magnitude: 0.3
- Applied: C-20261221-1

### R-20261218-1 · 2026-12-18 · Mermaid 13.0.0 rewrite (DOM-free core, text output); Chart.js 4.6.3, plotly.js 4.3.1, Flint 1.2
- Summary: Mermaid 13.0.0 (2026-12-16) is a ground-up rewrite: DOM-free `@mermaid-js/core`, per-diagram packages, 34 diagram types, `text -> parse -> layout -> render -> SVG/text` in Node, web workers and browsers with no DOM shims, and ASCII/text output. A browserless render or parse check could replace mermaid-cli's headless Chromium; recorded in kb/targets/mermaid.md as untested (point). Host lag still rules emitted syntax. Chart.js 4.6.2 (11-23) and 4.6.3 (12-06), plotly.js 4.3.1 (11-27): patch releases. Flint 1.1 (maps) and 1.2 (12-06: measured layouts, cyclic colour, slope charts, reference lines); still no Markdown target. vl-convert still 2.0.0rc; matplotlib 3.11.2; vega-lite, echarts, pele, mermaid-cli, @antv/mcp-server-chart: no release since 11-15. Practice and testing: not searched this pass beyond release feeds.
- Track: subject, tooling
- Sources: https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4013.0.0 ; https://github.com/microsoft/flint-chart/releases/tag/1.2 ; npm view <pkg> time (mermaid, chart.js, plotly.js, flint-chart-mcp)
- Magnitude: 0.45 (a better render or validation route for one target; not yet adopted)
- Applied: C-20261218-1

### R-20261120-2 · 2026-11-20 · plotly.js 4.3.0; Mermaid examples 2.1.0 only
- Subject: plotly.js 4.3.0 (2026-11-10) adds `domainpad` and a prototype-pollution fix; no chart-type change, cw.py unaffected. Mermaid: only @mermaid-js/examples 2.1.0 (2026-11-13, swimlane examples), so the 11.13 floor and `xychart-beta` hold. Tooling: nothing new (MCP chart server searches return directory noise; use npm downloads API and GitHub releases). Testing: nothing new (SciVisAgentBench, ChartEditBench predate the last check and match current practice). Sources: https://github.com/plotly/plotly.js/releases, https://github.com/mermaid-js/mermaid/releases. Magnitude 0.15. applied: Current understanding Targets line (RESEARCH.md only).

### R-20261120-1 · 2026-11-20 · Three books: Cairo 2013, Knaflic, Cisneros and Velez 2024, Engebretsen and Kennedy 2020
- Summary: Cairo, The Functional Art (New Riders 2013; ch. 2, 4, 6, 8, 9): normalize counts across unequal groups, area and maps for pattern only, overview before detail, nothing essential behind hover. Knaflic, Cisneros and Velez, Storytelling with Data: Before and After (Wiley 2024; ch. 1-5, 7, 10, 11, 15, 18): makeover faults (line over categories, forecast drawn as actual, single-series legend, angled labels, unsorted bars) and the eye-lands-first, one-accent, one-sentence checks. Engebretsen and Kennedy (eds.), Data Visualization in Society (Amsterdam UP 2020; ch. 5, 7, 11, 12, 24): source inside the image, caveats out of tooltips, log scales misread by lay readers, accessibility as a bundle, no Mercator for world choropleths. All practitioner or small qualitative samples (n = 16, 18, 60), so every rule entered as a warning or guidance, marked unverified.
- Not built, noted only (cheap to add later if a real chart needs them): font budget (two families), two-line gap (plot the difference), a marker on every point of a long line, mixed decimal places in labels, a missing axis title, undefined acronyms, a how-to-read line for unfamiliar types (Cairo ch. 4, 6, 8; Knaflic et al. ch. 3, 7, 11, 15).
- Cautions: Cairo's chartjunk memorability evidence rests on two small student studies (Inbar 2007; Bateman 2010); treat "embellish for memory" as a caution, never a rule. The Seeing Data findings appear here only second-hand (Engebretsen and Kennedy ch. 2, 8); cite the primary papers (Kennedy, Hill, Allen and Kirk 2016; Kennedy and Hill 2017) after reading them, not this book.
- Measured on a fixture set (tests/fixtures/lint, 10 good and 9 bad specs) and 24 builder outputs: every bad spec trips its own warning and no other; zero new warnings on the good set; on builder output only `source-in-image` fires (24 of 24, by design until `--source` is given). Details: technique-harvest notes, "Build 2026-11-20".
- Track: subject. Sources: the three books (ebook and PDF, read 2026-11-20).
- magnitude 0.3 · applied: C-20261120-1

### R-20261106-1 · 2026-11-06 · Obsidian 1.15 public: Pele replaces Mermaid; Mermaid 12.3.0
- Summary: Obsidian 1.15 went public 2026-11-02 (Publish switched 10-27) and draws with Pele, Mermaid 12.1.0 syntax, with the Mermaid setting gone. Pele 1.10 changed `%%` comment handling and fixed NaN XY charts; 1.13 takes XY colours from `plotColorPalette`. Mermaid 12.3.0 (11-03) adds no chart type; edge IDs may no longer contain brackets or pipes. Named xychart series on Pele are untested, so `xychart-beta` stays the default and the 11.13 floor holds until older installs age out. Owed: render `xychart-beta` with named series and cw.py's own-line `%%` note on Obsidian 1.15. plotly, Chart.js, ECharts, matplotlib, vl-convert and mermaid-cli not version-checked this pass.
- Track: subject, tooling. Sources: https://obsidian.md/changelog/, https://github.com/obsidianmd/pele/releases, https://github.com/mermaid-js/mermaid/releases
- magnitude 0.45 · applied: C-20261106-1

### R-20261030-1 · 2026-10-30 · plotly.js 4.2.0; quiet elsewhere
- Subject: plotly.js 4.2.0 (2026-10-29) adds `layout.legend.itemheight` and ternary spikelines and fixes an XSS through javascript: links in MathJax text; no chart-type change, cw.py unaffected. Mermaid: no release after 12.2.0 (develop has flowchart step numbers and ELK 0.12 pending). Chart.js 4.6.1, vl-convert and ECharts unchanged. Tooling: Flint 1.0 (2026-10-21) already logged; community chart skills found only on SEO registries. Practice and testing: nothing new.
- Track: subject. Sources: https://github.com/plotly/plotly.js/releases/tag/v4.2.0, https://registry.npmjs.org/mermaid
- magnitude 0.1 · applied: none (Current understanding edited)

Newest first.

### R-20261023-4 · 2026-10-23 · Quiet elsewhere (subject, tooling, practice, testing tracks)
- Summary: Unchanged since 2026-10-14: mermaid 12.2.0, @mermaid-js/mermaid-cli 12.0.0 (cw.py pin current), vega-lite 6.5.0, vl-convert 1.9.0.post1 with 2.0.0rc7 newest, plotly.js 4.1.2, plotly.py 7.1.0, kaleido 1.5.0, echarts 6.1.0, matplotlib 3.11.2, altair 6.3.0, python-pptx 1.0.2, apexcharts-mcp 0.10.3. `npm view @antv/mcp-server-chart version` returns 0.9.10 (modified 2026-09-21), so the 0.11.10 recorded on 2026-10-14 was wrong. Downloads in the week to 2026-10-22: antvis 2,193, flint-chart-mcp 1,610, apexcharts-mcp 470. New MCP registry "chart" entries are noise or narrow (cleanchart, regiabi chart-mcp, trade-chart). anthropics/skills: no commits since 2026-10-09. Practice: nothing new (an openai/plugins data-visualization router skill on Tessl is an unconfirmed lead). Testing: nothing new beyond RealChart2Code, Chart2Code, PlotCraft and Text2Vis.
- Track: subject, tooling, practice, testing
- Sources: https://registry.npmjs.org, https://pypi.org, https://api.npmjs.org/downloads/point/last-week/@antv/mcp-server-chart, https://registry.modelcontextprotocol.io/v0/servers?search=chart&limit=100, https://github.com/anthropics/skills/commits/main
- Magnitude: 0.1
- Applied: C-20261023-1 (RESEARCH.md only)

### R-20261023-3 · 2026-10-23 · Flint 1.0: interactions, Image-Charts backend, PNG/SVG from the MCP server (tooling track)
- Summary: Flint 1.0 (2026-10-21; flint-chart and flint-chart-mcp 1.0.1) adds linked brushing, annotations, semantic zoom and chart-table views, an Image-Charts backend (hosted image URL), and static PNG or SVG from the MCP server (resvg and napi-rs canvas); a Python port is in preview. Still no Mermaid, Markdown or PowerPoint target, no evidence-based type selection, no published benchmark. SKILL.md's "compiles to ... only" list was incomplete. Response: point (corrected the list), do not delegate.
- Track: tooling
- Sources: https://github.com/microsoft/flint-chart/releases, https://registry.npmjs.org/flint-chart-mcp/latest
- Magnitude: 0.3
- Applied: C-20261023-1

### R-20261023-2 · 2026-10-23 · Chart.js 4.6.0 and 4.6.1 (subject track)
- Summary: First releases since 2025-10 (both 2026-10-22). 4.6.0: pie, doughnut and polar-area spacing fix, scale-title stroke, filler no longer overshoots with `offset: true`, integer canvas dimensions (can shift pixels in image diffs). 4.6.1: trusted-publishing fix only. Nothing breaking, no new chart types, no v5 sign. cw.py loads `chart.js@4` from jsDelivr, so pages pick up 4.6.1.
- Track: subject
- Sources: https://github.com/chartjs/Chart.js/releases/tag/v4.6.0, https://registry.npmjs.org/chart.js
- Magnitude: 0.15
- Applied: C-20261023-1 (RESEARCH.md only)

### R-20261023-1 · 2026-10-23 · Obsidian 1.15.0 drops Mermaid for Pele (subject track; tooling note)
- Summary: Obsidian 1.15.0 Desktop (2026-10-22, Catalyst early access) says Obsidian no longer includes Mermaid; diagrams render with its own library Pele, "compatible with the latest Mermaid 12.1.0 syntax", with `.pele-*` classes and `--mermaid-*` CSS variables, and the "Show Mermaid diagrams" setting is gone. Public users stay on 11.13 until general release; once public, GitHub (11.16.1) becomes the portable floor. Pele's layout differs from Mermaid and the changelog lists no supported types, so xychart (non-beta) and named-series support are unconfirmed; default emission stays `xychart-beta` at the 11.13 floor. Pele itself (npm 1.9.0, MIT, zero dependencies, synchronous `render(text)` to SVG, claims every Mermaid 12.1.0 diagram type, no CLI or PNG) may be a browserless check; headless Node use is not stated. Response: note, revisit when 1.15 is public.
- Track: subject, tooling
- Sources: https://obsidian.md/changelog/2026-10-22-desktop-v1.15.0/, https://github.com/obsidianmd/pele, https://registry.npmjs.org/pele/latest
- Magnitude: 0.35
- Applied: C-20261023-1 (RESEARCH.md Current understanding, Open questions, Search plan)

### R-20261014-3 · 2026-10-14 · Quiet elsewhere; forum lines added to the search plan (subject, tooling, practice, testing tracks)
- Summary: Registries on 2026-10-14: plotly.py 7.1.0, chart.js 4.5.1, echarts 6.1.0, @observablehq/plot 0.6.17, matplotlib 3.11.2, altair 6.3.0, python-pptx 1.0.2, vl-convert 1.9.0.post1 stable with 2.0.0rc7 newest, flint-chart 0.5.1, @antv/mcp-server-chart 0.11.10 on npm (no GitHub release since 0.9.10), @mermaid-js/mermaid-cli 12.0.0 (the cw.py pin). anthropics/skills: only claude-api skill commits since 2026-10-03, no chart or dataviz change. Forums: Mermaid Discussions have a 2026-09-25 Q&A on layout changes between 11.12 and 12.0 (the ELK default already recorded); Plotly forum, Chart.js Discussions and Obsidian changelogs had nothing new for charts. Practice: no new agent chart workflow beyond Flint and the vendor MCP servers. Testing: no chart benchmark newer than RealChart2Code (arXiv 2603.25804) and Chart2Code (ACL 2026), both known; testing: nothing new. The search plan had no vendor-forum lines; added with URLs.
- Track: subject, tooling, practice, testing
- Sources: https://registry.npmjs.org, https://pypi.org, https://github.com/mermaid-js/mermaid/discussions, https://community.plotly.com, https://obsidian.md/changelog/2026-09-29-desktop-v1.14.3/, https://github.com/anthropics/skills/commits, https://arxiv.org/abs/2603.25804
- Magnitude: 0
- Applied: C-20261014-1 (RESEARCH.md Search plan only)

### R-20261014-2 · 2026-10-14 · ApexCharts ships an official MCP server (tooling track)
- Summary: `apexcharts-mcp` (github.com/apexcharts/apexcharts-mcp, npm since 2026-04-28, 18 versions, 0.10.3 on 2026-10-14; hosted at mcp.apexcharts.com/mcp) entered the official MCP registry on 2026-10-07. It exposes ApexCharts knowledge and generates and validates configs for charts, grid, gantt, tree, sankey, stock and maps. About 2,051 npm downloads in the week to 2026-10-12, against 3,948 for @antv/mcp-server-chart and 1,851 for flint-chart-mcp. Single-library, no evidence-based type selection, ApexCharts is not a chartwright target. Note only; revisit if ApexCharts becomes a target.
- Track: tooling
- Sources: https://registry.modelcontextprotocol.io/v0/servers?search=apexcharts, https://apexcharts.com/docs/ai/mcp/apexcharts/, https://api.npmjs.org/downloads/point/last-week/apexcharts-mcp
- Magnitude: 0.2
- Applied: C-20261014-1 (RESEARCH.md Current understanding only)

### R-20261014-1 · 2026-10-14 · Mermaid 12.2.0, Vega-Lite 6.5.0, plotly.js 4.1.2, kaleido 1.5.0 (subject track)
- Summary: Mermaid 12.2.0 (2026-10-13): opt-in mindmap `colorBy: depth`, ELK label and edge fixes, swimlane fixes; no xychart or chart-type change. Vega-Lite 6.5.0 (2026-10-08): exponential moving average transform, tooltip field filtering, fixes for facet sort with aggregates, missing facet data and explicit axis formats on normalized stacks; additive, no spec break. plotly.js 4.1.2 (2026-10-05): ResizeObserver resizing, image-export type fixes, redraw on font load; cw.py still loads 4.1.1 from the CDN, which is fine. kaleido 1.5.0 (2026-10-06): drops Python 3.8 and orjson, still needs Chrome. Host floors and every SKILL.md claim unchanged; the knowledge base's `version_checked` lines (kb/targets/plotly.md, vega-lite.md, matplotlib.md) lag by a patch or minor and can be bumped on the next chartwright-curate pass.
- Track: subject
- Sources: https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4012.2.0, https://github.com/vega/vega-lite/releases/tag/v6.5.0, https://github.com/plotly/plotly.js/releases/tag/v4.1.2, https://github.com/plotly/Kaleido/releases/tag/v1.5.0
- Magnitude: 0.1
- Applied: C-20261014-1 (RESEARCH.md Current understanding only)

### R-20261003-3 · 2026-10-03 · Quiet elsewhere (subject, tooling, practice, testing tracks)
- Summary: Registries checked on 2026-10-03: vega-lite 6.4.3, plotly.js 4.1.1, plotly.py 7.1.0, kaleido 1.4.0, chart.js 4.5.1, echarts 6.1.0, @observablehq/plot 0.6.17, matplotlib 3.11.2, python-pptx 1.0.2, vl-convert 1.9.0.post1 stable with 2.0.0rc7 newest; all as on 2026-09-17. antvis/mcp-server-chart: no GitHub release since 0.9.10 (2026-02-25). anthropics/skills and claude-plugins-official: no chart or dataviz changes since 2026-09-17. Practice: nothing new beyond Flint (R-20261003-2). Testing: no chart benchmark newer than those already in the 2026-09-17 report (Chart2Code, RealChart2Code, PlotCraft); testing: nothing new.
- Track: subject, tooling, practice, testing
- Sources: https://registry.npmjs.org, https://pypi.org, https://github.com/anthropics/skills/commits, https://github.com/antvis/mcp-server-chart/releases
- Magnitude: 0
- Applied: none

### R-20261003-2 · 2026-10-03 · Flint is a standalone agent chart compiler and MCP server (tooling, practice tracks)
- Summary: Microsoft Research and Renmin University's Flint, known on 2026-09-17 only as Data Formulator's internal chart language, now ships as `flint-chart` (TypeScript) and `flint-chart-mcp` (also hosted at flint.data-formulator.ai/mcp), MIT, about 4.3k stars, 0.5.1 on 2026-08-14, paper arXiv 2607.20775 (2026-07). The agent writes a compact semantic spec (70+ semantic field types, templates, named themes such as Economist or NYT); a deterministic compiler emits Vega-Lite, ECharts, Chart.js, Plotly or editable Excel. Same principle as chartwright (template plus parameters over generated code) and overlaps four of its sixteen targets; it has no evidence-based type selection, no Mermaid or other Markdown target, no PNG/SVG file path for documents and no PowerPoint. A comparable, well-used, maintained tool: point to it, do not delegate.
- Track: tooling, practice
- Sources: https://github.com/microsoft/flint-chart, https://www.microsoft.com/en-us/research/blog/flint-a-visualization-language-for-the-ai-era/, https://arxiv.org/abs/2607.20775
- Magnitude: 0.4
- Applied: C-20261003-1

### R-20261003-1 · 2026-10-03 · Mermaid 12.1.0 (subject track)
- Summary: Released 2026-10-02. ELK `orientFeedbackEdges` on by default (changes some ELK flowchart layouts), packet `bitOrder`, error diagrams now print the real parse message under "Syntax error in text" (helps verify Mermaid output when a host shows only the SVG), partial `xyChart` theme-variable overrides keep the generated defaults, gantt warns on unknown `after` ids. No chart-type or xychart syntax change; hosts still lag, so the portable floor (11.13, `xychart-beta`) is unchanged.
- Track: subject
- Sources: https://github.com/mermaid-js/mermaid/releases/tag/mermaid%4012.1.0
- Magnitude: 0.1
- Applied: none (RESEARCH.md Current understanding only)

### R-20260917-2 · 2026-09-17 · Library and target landscape (tooling, testing tracks)
- Summary: Measured versions, downloads and velocity for Mermaid, Vega-Lite, Plotly, Chart.js, ECharts, Observable Plot, D3, Recharts, Highcharts, matplotlib, seaborn, plotnine, Altair, bokeh; Mermaid host versions (GitHub, GitLab, Obsidian, Azure DevOps, Docusaurus, MkDocs); Office chart APIs; agent chart tools (antvis MCP and skills, Anthropic dataviz and data-visualization skills, QuickChart, Vega-Lite MCPs, Kroki); token-efficiency techniques with evidence. Full report `../../ai-docs/research/2026-09-17-libraries-and-render-targets.md`.
- Track: tooling, testing
- Sources: https://github.com/mermaid-js/mermaid/releases, https://mermaid.js.org/syntax/xyChart.html, https://github.com/vega/vl-convert, https://github.com/plotly/plotly.py/blob/main/CHANGELOG.md, https://github.com/antvis/mcp-server-chart, https://arxiv.org/abs/2601.15385, https://arxiv.org/abs/2401.11255
- Magnitude: n/a (initial)
- Applied: C-20260917-1

### R-20260917-1 · 2026-09-17 · Chart taxonomy and selection evidence (subject, practice tracks)
- Summary: Cross-referenced the FT Visual Vocabulary, Data Visualisation Catalogue, From Data to Viz, Abela, the Vega-Lite, Plotly, ECharts and Mermaid galleries, and Datawrapper/Flourish menus into one taxonomy with rising and declining types; collected the perception evidence (Cleveland and McGill, Heer and Bostock, Skau and Kosara, Franconeri et al., Bateman et al.) and practitioner rules; surveyed how LLM systems choose charts (Draco, CompassQL, LIDA, Data Formulator, VegaChat) and the benchmarks (nvBench 2.0, VisEval, ChartMimic, Chart2Code). Full report `../../ai-docs/research/2026-09-17-chart-taxonomy-and-evidence.md`; distilled into `kb/rules/`.
- Track: subject, practice
- Sources: https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary, https://datavizcatalogue.com, https://www.data-to-viz.com, https://www.datawrapper.de/blog/chart-types-guide, https://journals.sagepub.com/doi/10.1177/15291006211051956, https://eagereyes.org/pie-charts
- Magnitude: n/a (initial)
- Applied: C-20260917-1

### R-20261217-1 · 2026-12-17 · ChartJudgeBench; affective connotation of colors; hazard-map lightness; episodic vs thematic framing
- Summary: ChartJudgeBench: LMM judges of chart-to-code output are unreliable, so do not grade chart quality with a VLM alone. Color affect of a chart is predictable from its colors. Lightness variation between and within hazard maps shifts risk decisions. Episodic titles raise emotional response over thematic ones. Notes for the knowledge base's color and annotation entries. Color affect: https://arxiv.org/abs/2608.10169; hazard maps: https://doi.org/10.1109/tvcg.2026.3713087; framing: https://arxiv.org/abs/2607.00103.
- Track: subject
- Sources: https://arxiv.org/abs/2609.24210
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-keepers.json)

### R-20261218-3 · 2026-12-18 · ETV-bench: A Controlled Benchmark for Visual-Encoding Verification in Charts
- Summary: When printed value labels conflict with bar lengths, positions or angles, eight VLMs read the labels and miss the encoding error; label-error detection far outpaces visual-encoding-error detection. For chartwright: when using a VLM to check a rendered chart, also render it with value labels stripped (or compare against the source data programmatically), since labels mask wrong geometry.
- Track: subject
- Sources: https://arxiv.org/abs/2612.08144
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b1-keepers.json)

### R-20261218-2 · 2026-12-18 · Revisiting Channel Effectiveness: A Multi-Dimensional Evaluation with Primitive Visual Stimuli
- Summary: Crowdsourced tests of seven channels across accuracy, discriminability, separability and pop-out show rankings shift by task: position wins overall but accuracy depends on a fixed spatial anchor, discriminability varies by value range, and length is accurate yet weak at pop-out. For chartwright: choose the channel by the reader's task (estimate vs spot vs separate) and give position encodings a shared baseline; use color/luminance, not length, for highlights meant to pop.
- Track: subject
- Sources: https://arxiv.org/abs/2608.04435
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b1-keepers.json)

### R-20261219-1 · 2026-12-19 · Towards Adjacency-Aware Categorical Color Palettes: Algorithm, Evaluation, and User Preferences
- Summary: Adds adjacent luminance contrast to palette optimization so stacked bars and pies stay legible; users prefer it. For chartwright: order palette colours so neighbours differ in lightness.
- Track: subject
- Sources: https://doi.org/10.1145/3820253.3831377
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261219-2 · 2026-12-19 · Quantitative Metrics for Edge Bundling of Network Visualizations
- Summary: Edge-, bundle- and global-level metrics (ambiguity, clutter) for comparing edge bundling outputs. Watch item for chartwright network charts.
- Track: subject
- Sources: https://doi.org/10.1111/cgf.70443
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261220-1 · 2026-12-20 · Visualization Autocomplete: Visualization Authoring via Stepwise Design Recommendations
- Summary: Treats chart design as a sequence of steps and recommends the next concrete step from common practice; users can step in or delegate several. For chartwright: a stepwise authoring checklist instead of one-shot chart specs.
- Track: subject
- Sources: https://arxiv.org/abs/2607.15608
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)

### R-20261220-2 · 2026-12-20 · Living Dashboards: Automatically Self-Updating Visualization Dashboards
- Summary: Dashboard views wither when neglected and revive when used again, from interaction and natural-language queries; adding or retiring views is left to the user. For chartwright dashboards: a usage-driven pruning rule.
- Track: subject
- Sources: https://arxiv.org/abs/2610.08393
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)
