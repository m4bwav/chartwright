# Changelog (plugin)

Semantic versions of the chartwright plugin. Per-skill and knowledge changes are logged in `skills/*/CHANGELOG.md`.

## 1.15.1 (2027-01-01)

- `cw.py lint` no longer ends in a traceback on JSON of another shape. A list of charts is checked chart by chart. A number, a text, null, an empty list or an object without a chart (a Kubernetes file with a `spec` too) is a `not-a-spec` finding; an object without one had passed as "no findings". A part of a chart with the wrong shape (a list as `encoding`, a number as `data`, text as a layer) is a `malformed` finding that names the place, and the rest is still checked. A file with a byte order mark is read. Tried with every node of 35 specs replaced by 13 odd values: of 28,808 runs 5,746 had ended in a traceback, now none. The findings on the 639 example specs of Vega-Lite and 76 from public repositories are the same as before. `true` and `false` for an axis, a legend or a scale are read as Vega-Lite reads them: the default, and none.

## 1.15.0 (2026-12-31)

- `cw.py build` no longer adds up rates. A bar per state from a table of counties drew the sum of the county birth rates (588 too high in the median state) with only a note that rows had been summed. It now stops, says why, and names the ways on. Parts of one whole, which do add up to 1 or 100, still pass, and so does `--agg sum`.
- `--weight COLUMN` combines such rows into the rate of the whole. Checked against the Census figures for 51 states: birth, death and migration rates built from 3,144 counties and weighted by population are off by 0.02 or less in the median state. The plain average of the counties was off by 0.6 to 2.1 and had 5 to 8 of the top ten states right. County unemployment weighted by labor force came within 0.06 points of the published rate in every state, the plain average within 1.5. Weights may be written `$5`, `12%` or `1,000`.
- A note when a stock such as population or a balance is added up over the years of the file, and when ages, prices, scores or speeds are.

## 1.14.0 (2026-12-30)

- Scatter plots with a series no longer depend on the order of the file. Every target drew one series over the other, so the last one hid the rest. `cw.py build` now mixes the points of all series, the same way on every run, for Vega-Lite, Word, Plotly, ECharts, Observable Plot and matplotlib; the legend keeps one entry per series. For Chart.js, QuickChart, Excel, PowerPoint and Google Sheets, which draw series by series, a note says how much of a series lies under another.
- A note names scatter plots with many points in few places, where no order helps (`582 points stand in about 20 places`).
- A scatter plot with a missing x value (`NA`, blank) keeps its axis of numbers or dates: `build` leaves such rows out and says how many. Vega-Lite made a category of every number. Seen in 10 of 94 charts from public tables.
- A note when a scatter plot has names or dates on x and the target only knows numbers there: the chart came out empty without a word.
- ECharts scatter and bubble plots fit their axes to the data. Both started at 0, so a chart over years was one stripe at the right edge.
- Measured on 97 public tables that were not used while building, each drawn twice with its series in opposite order: a series gained or lost more than a tenth of the coloured area in 60 matplotlib charts and 50 Vega-Lite charts, now in 5 and 7. Plotly: 13 of 15, now 3; ECharts: 13 of 15, now 7. What is left mostly has many points in few places.

## 1.13.0 (2026-12-30)

- `cw.py build --focus NAME` draws the series a chart is about in colour and all others in one grey, with one entry for them in the key. Two names work too, and without `--series` it takes the name of a bar. The line is thicker and lies on top; in a stack the segment sits on the axis. For lines, steps, scatter plots and bars in Vega-Lite, Word, Chart.js, QuickChart and matplotlib; other targets say how to do it by hand. The two colours and the grey also differ in greyscale and for red-green colour blindness.
- `cw.py lint` no longer warns about such charts: one grey for thirteen series counts as one colour, and bars that stand apart are no touching segments.
- `--focus` says so when the name has no number to draw, and asks which one you mean when two names differ only in capitals.
- Grouped bars over years or months stand side by side in Vega-Lite. They were drawn as one stack, since Vega-Lite ignores the offset on a time scale. `cw.py lint` names the fault in other specs (`offset-on-scale`).
- Axis titles of columns with a dot in the name show no backslash any more.
- Drawn from public tables that were not used while building: 178 charts in the last draw, 177 with the named series in its colour and one where that name had no number. No value changed. Without the option, 11 of the 91 charts with a series gave the named series a colour that another one had too, since the palette starts again after ten.

## 1.12.0 (2026-12-30)

- `cw.py build` no longer joins a line over years, quarters, months or weeks that have no row. The place stays empty, so the line breaks (a column chart keeps a free slot), and a note names the missing periods. Mermaid, PlantUML and the terminal cannot draw a gap: there the note says which two periods stand side by side. `--flag joinGaps` brings the old drawing back. Days are left alone, since markets and offices rest at weekends.
- Charts over time run from old to new even when the table does not, for example when its blocks start in different years. `--flag keepOrder` keeps the order of the file; columns ranked by value keep theirs.
- When the steps are uneven, a note says that the slopes are not to scale in targets that give every label the same room.
- `cw.py data` warns about missing periods (`missing-periods`).
- Measured on 139 line charts of public tables that were not used while building: 52 had a line that ran over a missing or misplaced period, and nothing said so. Now 22 have one, each with uneven steps and with a note that says so.

## 1.11.0 (2026-12-30)

- Histograms of rounded values no longer show teeth and gaps that are not in the data. `cw.py build --chart histogram` for matplotlib, Vega-Lite and Observable Plot now finds the rounding step of the values and makes every bar a whole number of steps wide; when few values are possible, each has its own bar around the value. Before, 51 of 194 public columns of rounded numbers came out with false gaps or bars that could hold half as many values again as their neighbours in matplotlib, 13 in Observable Plot and 6 in Vega-Lite. In Vega-Lite the largest value was drawn with the one before it, which hid a gap between them. Values too fine for this (over 5,000 steps) keep the default of the library.
- Vega-Lite charts of columns with a dot, a bracket or an apostrophe in the name (`Sepal.Length`, as R writes them) were empty: Vega-Lite reads the dot as a path into the row. The names are escaped now, in every chart type.
- `cw.py lint` compares every pair of colours as a reader with red-green colour blindness sees them (`red-green-pair`), not only the first two hues.

## 1.10.0 (2026-12-22)

- `cw.py data` warns about rows dated after today (`future-dates`: years, months, days, quarters such as `2027-Q1`, and slash dates) and about values that look interpolated or projected (`filled-in`). Both are warnings only; `--strict` still fails only on bad dates and duplicate keys.

## 1.9.0 (2026-12-22)

`cw.py build` was run on small files with known answers for all targets, and the charts were looked at. Many did not show the data. Charts built with 1.8.0 or earlier from such files are worth building again.

- Rows that share a category are now combined the same way everywhere, by sum or as `--agg` says; pies, heatmaps, slopes and calendars used to keep one of them. Scatter, bubble, box plot, histogram, strip and beeswarm keep each row instead of adding rows up. The size column of a bubble chart reaches Plotly, Chart.js, ECharts, PowerPoint and Excel.
- Mermaid: a value from a million up was written with an exponent, which is a syntax error. Series carry their names (a legend from Mermaid 11.17 on) and colours that can be seen on white and on GitHub's dark page; the default first colour can hardly be. `--flag showData` prints the values on bars, a donut has its hole (11.16 on), and a note says what Mermaid cannot draw: gaps, negative bars, bars side by side.
- Vega-Lite: months, weekdays, quarters and weeks stay in the order of the file instead of A to Z. `2026-Q1` gave an empty chart, dates moved by the reader's time zone, a calendar heatmap stood on the wrong weekday west of Greenwich, and an empty cell was drawn as 0.
- Plotly: labels such as `10-11` are no longer read as dates, and heatmaps run from light to dark. Chart.js, PowerPoint, Excel and Google Sheets: areas and bars start at zero. Google Sheets: bar charts put their values on the axis the API asks for. PowerPoint: the scatter script no longer ends with an error, and negative bars are not white. PlantUML: negative bars stay inside the picture and each series has its colour. matplotlib: grouped bars stand side by side, and an empty cell no longer stops the script.
- `cw.py lint` warns when labels with an order of their own would be drawn A to Z (`label-order`), and `uneven-time` fails only when the steps differ.
- `--y` is not needed for a histogram. A missing `--y` or `--series` is said in one line, `cw.py render` takes a relative `--in`, notes go to stderr so that stdout holds only the chart, and `--help` describes every command and option.
- `cw.py render` leaves your files alone. It unpacked a Mermaid block into a file named after the source and then deleted that file, so rendering an `x.mmd` written by `build` deleted `x.mmd`, and rendering `notes.md` deleted a `notes.mmd` beside it. With PlantUML it could move an earlier picture away. Files lost this way by 1.8.0 or earlier are not in a recycle bin; `build` writes a chart again.
- `render`, and `build` with `--out`, end with exit code 1 when they wrote no file (it was 0). A Mermaid error shows its reason instead of the end of a stack trace, and a picture left from an earlier run is not reported as written.
- `build` takes `--in` as another name for `--data`, as `render` does, and says when `--png` does nothing for a target. `cw.py ... | head` ends without an error. `index`, `note` and `tested` keep the line ends of the files they rewrite.
- Knowledge base: GitHub draws with Mermaid 12.3.0 (read from its viewer on 2026-12-22). The donut is native in Mermaid; the diverging bar is not, since bars below zero are drawn upwards before Mermaid 13. The recipes for bubble, heatmap and strip named options or columns that do not work.

## 1.8.0 (2026-12-22)

- Tables. `cw.py build --chart table` writes a Markdown, HTML or terminal table from a CSV: one column per measure (`--y A,B,C`) or a crosstab (`--y cost --series year`). Numbers stand right with one count of decimals and thousands separators, a repeated unit moves into the header, codes and years stay text, rows and columns are ranked by value unless their labels have an order. `--flag total` adds sums, but never of rates or averages. Until now the knowledge base sent readers of exact values to a table and the builder refused to make one. Rules: Few 2012, *Show Me the Numbers*, chapter 8.
- `cw.py lint notes.md` checks the tables of a Markdown file: number columns that are not right-aligned, mixed decimals, mixed units, and rows whose last cells GitHub drops because a pipe inside backticks still ends a cell. `--fix` right-aligns the number columns and escapes those pipes; every other byte stays. In about 3,000 tables from working repositories 94% of the 657 number columns were not right-aligned, and 42 tables had lost text in 67 rows, 53 of which the fix restores. In 10,222 tables from the docs of 12 public repositories it was 72% of 1,877 columns, and 157 rows in 75 tables. `--fix` is for pages GitHub renders; a Jekyll site needs no escape inside backticks and would show the backslash.
- Small multiples: panels are ranked by value instead of A to Z, and they wrap after three. `columns` stood inside `facet`, where Vega-Lite ignores it, so six panels came out in one long row; the recipe on the page had the same fault. New warnings `panel-scales` (number and time scales only), `panel-order` and `facet-columns`. A faceted chart whose panels have their own scales is no longer reported as a dual axis.
- Maps and heatmaps in a series: new warning `colour-scale-drift` when several charts colour one measure on different scales, and recipes for one shared set of classes. On 2,703 census tracts with classes per map, a rise of 5.5% looked like no change (Rey, Arribas-Bel and Wolf 2023).
- `cw.py lint` no longer stops with an error on a spec whose data are bare numbers, CSV text or nested JSON. That was 9 of the 636 official Vega-Lite examples.
- `--target markdown` is another name for `mermaid`. Titles in `--html` pages are escaped. The table page has Word and Excel recipes whose header row repeats on every page; it used to call both a picture.

## 1.7.3 (2026-12-21)

- `cw.py` pins the Mermaid CLI that `npx` runs to 12.2.0 (was 12.0.0), which fixes a directory-permission problem. Checked with a real render to SVG.

## 1.7.2 (2026-12-21)

- `cw.py build --target plotly --html` and `cw.py render --target plotly` load plotly.js 4.3.1 instead of 4.1.2, which lacked two security fixes (`javascript:` links in MathJax text, prototype pollution through plot API calls). Pages written earlier keep their old script tag.
- Target pages for Plotly, Vega-Lite, Chart.js and Mermaid checked against the current releases. Details: `skills/chartwright/CHANGELOG.md` C-20261221-1.

## 1.7.1 (2026-12-20)

- Chart gallery. `examples/gallery/` holds one example per chart type, 83 in all: `gallery.json` (the page groups, and for each chart the `cw.py build` arguments or a hand-written source, what the picture shows and the formula that turns the data into marks), sample CSVs, 8 hand-written Vega-Lite specs and 46 matplotlib scripts. `dev/build_gallery.py` checks the manifest against `kb/charts/`, draws the pictures with the commands the pages print, and writes the wiki's Gallery index and its 11 group pages. All the sample data is invented and each picture says so. Tests: `tests/test_gallery.py`.
- `cw.py build --target vega-lite` accepts the kb slug `dot-plot`; it knew the chart only as `dot`.
- Three Vega-Lite recipes corrected after rendering them for the gallery: sparkline (`"axis": null` on each channel, since `"config": {"axis": null}` left the axes drawn), density (`"stack": null`, since the coloured areas were stacked), error bars (sort by the mean field, since `"sort": "-x"` gave alphabetical order across the two layers). Details: `skills/chartwright/CHANGELOG.md` C-20261220-2.
- README: a Gallery section, 83 chart types in place of "about 80", the newer `build` flags and `lint` in the CLI block, `python-docx` among the renderers, and a `new-chart` example that runs (`horizon` already exists). The root `plugin.json` still said 1.6.0; it now matches `.claude-plugin/plugin.json`.

## 1.7.0 (2026-12-20)

- `cw.py build`: `--log-y` (vega-lite line, multi-line, step, scatter) sets a log y axis and says so in the axis title, so the log-axis lint passes; `--partial-from <x>` draws an incomplete last period dashed with a complete/partial key, so a period cut mid-way is not read as a fall. Found charting OpenAlex works per year (exponential growth, snapshot cut in October).

## 1.6.0 (2026-12-05)

- build-and-verify: annotation budget rule (at most two callouts per panel or step, repulsion and clamp placement, numbers from the data). Idea from Aaryan1524/Visualize (MIT), method only.

## 1.5.1 (2026-11-29)

- New `dev/build_directory.py` writes `directory/`, the copy submitted to the Claude plugin directory: skills and `kb/` filtered to Markdown, text, JSON, YAML and raster images, without AGENTS.md or CLAUDE.md, plus the manifest (description says the CLI is in the GitHub repository), icon, LICENSE and a README note. The directory refuses scripts and other file types from unverified organizations, so `scripts/cw.py`, tests, examples and evals stay in the full repository. Fails over 512 files or a file over 250 KB. `.gitignore` keeps the directory icon. Rebuild after changing skills or kb.

## 1.5.0 (2026-11-21)

- `cw.py lint` gains ten warnings from round 7 books (Few 2006, Knaflic 2015, Cairo 2019, Abbott 2024): `missing-chart-title`, `secondary-axis`, `meaningless-zero`, `endpoint-only-line`, `uneven-time-intervals`, `band-no-coverage`, `heatmap-no-key`, `highlight-too-much`, `adjacent-contrast`, `text-contrast`. Several specs or `--dashboard` lint each panel and add `colour-drift`, `colour-collision` and `mixed-media`. `cw.py data` reports blank strings, mixed types, bad dates, duplicate keys and fallback values (Dale 2016; `--strict` exits 1 on bad dates or duplicates). Hand-written D3 notes in build-and-verify. The no-dual-axes rule stays despite Few. Details: `skills/chartwright/CHANGELOG.md` C-20261121-1.

## 1.4.0 (2026-11-20)

- `cw.py lint` gains nine book-rule warnings: `not-normalized`, `line-over-categories`, `forecast-as-actual`, `legend-single-series`, `angled-tick-labels`, `unsorted-bars`, `source-in-image`, `log-axis-unexplained`, `caveat-in-tooltip-only`. `cw.py pick` warns `precision-on-area` and `map-not-needed`. `cw.py build` (Vega-Lite, docx) gains `--source`, `--forecast-from` and `--highlight-latest`. Selection rules, choropleth guidance and the verify step (a makeover checklist, accessibility as a bundle) gain the same sources: Cairo 2013, Knaflic, Cisneros and Velez 2024, Engebretsen and Kennedy 2020. Details: `skills/chartwright/CHANGELOG.md` C-20261120-1.

## 1.3.0 (2026-11-19)

- `cw.py lint` gains three warnings from Ware 2012 ch. 3-4: `low-contrast-mark` (point, line or text colour under 3:1 against the background with no stroke), `heavy-fill` (dark saturated area fills), `rainbow-scale`. Selection rules gain colour weight, highlight hull and level caps; document charts gain one mapping per document. Details: `skills/chartwright/CHANGELOG.md` C-20261119-2.

## 1.2.0 (2026-11-19)

- New `cw.py lint SPEC.json`: integrity checks on a Vega-Lite spec from Tufte 2001 and Munzner 2014. Fails (exit 1 with `--strict`): lie factor outside 0.95-1.05 on bars or areas, dates on an ordinal axis, a squared size scale. Warnings: hue for ordered data, a ramp on categories, colour plus opacity on two fields, colour budget, red-green pair, greyscale collapse, heavy grid, 20 numbers or fewer, a lone short series, all-caps title, a tall time series. Selection rules, build defaults, document-chart rules and a failure-level line in Step 6 gained the same sources. Details: `skills/chartwright/CHANGELOG.md` C-20261119-1.

## 1.1.0 (2026-11-17)

- Knowledge additions from book notes: preattentive pop-out behind the single-highlight rule, drill-down versus drill-through for dashboard requests, and the ensemble-versus-actual histogram pattern. Book rules, unverified. Details: `skills/chartwright-curate/CHANGELOG.md` C-20261117-1.

## 1.0.0 (2026-11-09)

- First stable release. No change in behaviour from 0.8.6; the skills, knowledge layout and CLI are now treated as stable, so breaking changes will need a 2.0.

## 0.8.6 (2026-10-17)

- Knowledge corrections from the chartwright-curate refresh. Mermaid treemap (11.8), venn (11.13) and wardley (11.14) no longer claimed to need 12.0, so treemap and venn stay in Markdown on GitHub and Obsidian. Dual-axis guidance follows Datawrapper's 2026 reversal: still two panels or indexing for trend questions, a colour-keyed dual axis allowed when absolute levels matter. The evidence set gains the VIS 2026 channel-effectiveness revision (preprint). Details: `skills/chartwright-curate/CHANGELOG.md` C-20261017-1 to -4. Also carries the 2026-10-14 target version re-check (C-20261014-1), which had no version of its own.

## 0.8.5 (2026-10-05)

- Copilot-ready: a root `plugin.json` (Agent Plugins 1.0 shape: `$schema`, at most 10 lowercase-hyphenated keywords, author URL) so GitHub Copilot CLI and the awesome-copilot marketplace find the plugin; the awesome-copilot intake gates look only at `.github/plugin/`, `.plugin/` or the root, never `.claude-plugin/`. Claude Code still reads `.claude-plugin/plugin.json`; keep both versions equal. Installed with Copilot CLI 1.0.92 and `vally lint` (0.17.0) passes. The release tag v0.8.5 is the ref awesome-copilot pins.

## 0.8.4 (2026-10-04)

- Ready for the Claude directory. `cw.py` pins the Mermaid CLI that `npx` runs when `mmdc` is not installed to `@mermaid-js/mermaid-cli@12.0.0` (it ran whatever npm served that day); rendered to SVG through the pinned path and the 45 tests pass on Windows. The README gains a Privacy section that lists every route that reaches the network (QuickChart URLs, kroki.io for PlantUML, CDN libraries in the web page targets, the npx download). plugin.json gains `documentationUrl` (the wiki), `supportUrl` and `privacyPolicyUrl` for the directory listing. kb/INDEX.md and index.json regenerated (date only). Details: `skills/chartwright/CHANGELOG.md` C-20261004-1.

## 0.8.3 (2026-10-03)

- Evergreen refresh of the chartwright skill (was due 2026-10-01). The skill now names Microsoft's Flint (`microsoft/flint-chart`, an MIT chart compiler and MCP server) as an optional backend for users who already run it, after chartwright picks the chart type; nothing is installed or delegated. Mermaid 12.1.0 noted in the research (no chart syntax change); every other library unchanged since 2026-09-17. Learning IDs in the skill renumbered to the protocol's `L-NNN` form. Details: `skills/chartwright/CHANGELOG.md` C-20261003-1 and -2, RESEARCH.md R-20261003-1 to -3. Trigger and decoy evals 5/5.

## 0.8.2 (2026-09-26)

- Both skill descriptions rewritten so a model can tell them apart. `chartwright` now opens with "Builds a chart or graph from data" and keeps the chart words; `chartwright-curate` opens with "Maintains chartwright's knowledge base" and drops chart-type lists. Each ends with one "Not for ..." clause naming the other. Lengths 970 and 829 characters (were 1,523 and 1,303), both under the Agent Skills limit of 1,024 that Copilot enforces. TF-IDF cosine between the two fell from 0.77 (near-duplicate) to 0.33 in the context-health selection check.
- New `evals/` folder at the plugin root: nine trigger and decoy cases in the `claude plugin eval` format (prompt.md plus `tool_used` graders on the Skill tool). Run: `claude plugin eval . --ablation none --no-publish -j 4`. First run 9/9 on Windows 11.

## 0.8.1 (2026-09-18)

- `kb/INDEX.md` now links every chart slug to `charts/<slug>.md`, every target to `targets/<slug>.md`, and ends with a Rules section linking `kb/rules/*.md`; its header links `SCHEMA.md` and the plugin README. Nothing parses the table back (`cw.py` reads `index.json`), so agents read it as before, and the index stays about 1/26 the size of the charts folder. Reason: the knowledge base is read by people in Obsidian and on GitHub as well as by agents; without links its 99 entries were orphans in a graph view (the obsidian-notes lint reported 108 orphans in this repo, now 0). The README gained an entry-points paragraph for the same reason. `tests/test_cw.py` asserts the linked form.

## 0.8.0 (2026-09-18)

- Every target now carries `tested:` (platform, date, what was proven, or `untested`), shown in `kb/INDEX.md` and `cw.py targets`. The chartwright skill compares it with the user's platform before building, says when a target is unproven there, and asks before continuing; a successful or failed test is recorded with the new `cw.py tested` command and a changelog entry. README section "Tested where" invites reports from other platforms.

## 0.7.0 (2026-09-18)

- Composed recipes beyond Vega-Lite: Plotly and matplotlib now build waterfall, dumbbell and bullet; the dumbbell accepts wide form (`--y2`) in all three targets and long form (`--series` with two ends) as before. All rendered and inspected.

## 0.6.0 (2026-09-18)

- `--y2` names a second numeric column. Vega-Lite now composes bullet (actual bar, target tick, optional poor band), range-band (area between `--y` and `--y2`, optional centre line), connected-scatter (path in `--series` order with labels) and bump (rank 1 on top, entity labels); observable-plot gains range-band, timeline and dumbbell through the same flag. All four rendered and checked.
- Chooser regression set: seven real questions locked in `tests/test_cw.py`.

## 0.5.0 (2026-09-18)

- Five more targets with builders and tests: `plantuml` (`@startchart`, 1.2026.0+), `d2` (network and tree edges; D2 has no data charts), `observable-plot` (mark snippet and page, Plot 0.6.17), `gsheets` (values plus `addChart` request for the Sheets API), `docx` (python-docx script that renders the Vega-Lite PNG and writes heading, picture, caption). Sixteen targets, wired into all 82 chart files.
- From two fresh-session runs on a real README and a Word destination: `--json` and `--strict` are accepted after the subcommand; Mermaid bars get an explicit `0 --> max` axis; the Vega-Lite ranked bar sorts by value; the chooser no longer lets generic words (each, one, take) score, and "how long" or "how much" reads as magnitude; `render --target mermaid` deletes its extracted `.mmd`.

## 0.4.0 (2026-09-18)

- Targets `xlsx` (openpyxl data sheet plus native chart, with builder and render) and `gdocs` (image routes into Google Docs; verified by creating a Doc from HTML with QuickChart images). Eleven targets total.

## 0.3.0 (2026-09-18)

- Three more targets with builders: `echarts` (option JSON and page), `pptx` (editable PowerPoint chart via python-pptx), `quickchart` (Chart.js config as an image URL). Nine targets total, wired into all 82 chart files.
- Both skills rewritten as short routers with `references/` files loaded on demand.
- Document path verified end to end on `examples/report/`. Repository made public.

## 0.2.0 (2026-09-18)

- New `terminal` render target (block sparklines and bars, UTF-8 forced on Windows). `cw.py build` composes seven more Vega-Lite charts (dumbbell, slope, waterfall, calendar-heatmap, diverging-bar, stacked-bar-100, small-multiples) and emits named Mermaid series with `--flag namedSeries`. Fresh-session evals: chartwright triggers and holds on a decoy; chartwright-curate description tuned after an undertrigger.

## 0.1.1 (2026-09-18)

- Builder aggregates duplicate x values (`--agg sum|mean|none`), chooser matches chart names as exact words with funnel and budget synonyms, three chart files completed (density-2d, correlogram, quadrant), first eval run recorded (actions and decoys pass on evidence; trigger cases inconclusive because the plugin was installed mid-session).

## 0.1.0 (2026-09-17)

- First release: `chartwright` and `chartwright-curate` skills (evergreen), knowledge base of chart types across the FT Visual Vocabulary families plus hierarchy, relationship, single-value and table, five render targets (mermaid, vega-lite, plotly, chartjs, matplotlib), `scripts/cw.py` (index, validate, list, show, pick, data, build, render, new-chart, new-target, note, doctor, targets), unittest suite, ai-docs handoff set.
- Research basis: `ai-docs/research/2026-09-17-chart-taxonomy-and-evidence.md` and `ai-docs/research/2026-09-17-libraries-and-render-targets.md`.
