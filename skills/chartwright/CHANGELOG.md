# Changelog: chartwright

Every change to [SKILL.md](SKILL.md) and its companions, newest first, each with the reason. Reasons cite findings in [RESEARCH.md](RESEARCH.md) (`R-`), lessons in [LEARNINGS.md](LEARNINGS.md) (`L-`), and test runs in [TESTS.md](TESTS.md) (`T-`). State in `evergreen.json`. Protocol: the installed evergreen plugin (`protocol: "plugin"` in evergreen.json).

Entry shape: `### C-YYYYMMDD-n · date · one-line summary`, then `because:` (IDs or "user request"), `files:` (file and section), and a sentence on what changed. Cite section headings, not line numbers.

### C-20270101-1 · 2027-01-01 · lint reads JSON of any shape (1.15.1)
- because: a run of our own tools over public files: `cw.py lint` ended in a traceback on a list of charts
- files: scripts/cw.py (well_formed, _charts_in, cmd_lint, lint_dashboard), tests/test_cw.py (LintOddJson)
- The rules read a cleaned copy of the spec; a part of the wrong shape is a `malformed` finding, a file without a chart a `not-a-spec` finding, a list is checked chart by chart.

### C-20261231-1 · 2026-12-31 · Rates are not added up; --weight (1.15.0)
- because: R-20261231-1
- files: scripts/cw.py (_check_sum, _weighted, _is_rate, _one_whole, cmd_build), tests/test_cw.py (RatesDoNotAddUp), kb/rules/selection.md (section 4), references/build-and-verify.md
- `build` combined the rows of a category by a sum, for a rate too; only the table refused. Now every chart with one value per category refuses, and `--weight` gives the rate of the whole. A stock added up over time and a level (age, price, score, speed) get a note, since those sums are sometimes meant.

### C-20261230-6 · 2026-12-30 · Scatter plots mix their series (1.14.0)
- because: R-20261230-4
- files: scripts/cw.py (_mixed, _in_turns, _buried, build_vega_lite, build_plotly, build_echarts, build_observable_plot, build_matplotlib), tests/test_cw.py (MixedScatterTests), kb/charts/scatter.md, references/build-and-verify.md
- Points were drawn series by series, so the order of the file decided which group a reader saw. Targets with a colour per point get the points in a fixed mixed order; Plotly and ECharts get each series in twelve parts, taken in turns. The others print a note. ECharts scatter axes fit the data. The check before the release added three things: category axes keep the order of the file (Vega-Lite, Plotly), rows without an x value are left out with a note (`cmd_build`), and a note names a scatter plot that a target would draw empty.

### C-20261230-5 · 2026-12-30 · Grouped bars over time stand side by side in Vega-Lite (1.13.0)
- because: found while checking C-20261230-4 on fresh tables: every grouped bar chart over years came out as one stack, with or without `--focus`
- files: scripts/cw.py (build_vega_lite, _vl_names, _empty_periods, lint_round7, lint_vega_lite), tests/test_cw.py (GroupedOverTimeTests, FocusTests)
- Vega-Lite ignores xOffset on a time scale, so the periods are now places on an ordinal axis; lint names such specs (offset-on-scale). Uneven steps get a note, since that axis is not to scale. Also: a bar chart with a series is a stack for `--focus` too, and titles show a dotted name without its backslash.

### C-20261230-4 · 2026-12-30 · `build --focus`: one series in colour, the others grey (1.13.0)
- because: R-20261230-3
- files: scripts/cw.py (_focus, _vl_focus, build_chartjs, build_matplotlib, lint_vega_lite, _shares_a_place), tests/test_cw.py (FocusTests), kb/charts/line.md, kb/rules/evidence.md, references/build-and-verify.md
- A dozen chart pages advise it, and the builder could only colour everything. The linter warned about charts that followed the advice (colour budget, greys alike, touching segments); it no longer does.

### C-20261230-3 · 2026-12-30 · Lines break where a period has no row (1.12.0)
- because: R-20261230-2
- files: scripts/cw.py (_missing_periods, _in_time, _empty_periods, cmd_data), tests/test_cw.py (MissingPeriodTests), kb/charts/line.md, kb/charts/dumbbell.md
- Only the lint for Vega-Lite named a gap; the builder drew 2008 and 2012 as neighbours in every target with one slot per label. It now fills in empty rows for a regular run of periods, sorts by time, and names what it cannot draw.

### C-20261230-2 · 2026-12-30 · Vega-Lite finds columns with a dot in the name (1.11.0)
- because: found while checking C-20261230-1 on fresh public tables: 18 of 466 columns gave an empty chart, all with a dot in the name
- files: scripts/cw.py (_vl_names, diverging-bar sort), tests/test_cw.py (VegaNameTests)
- Names with a dot, a bracket or an apostrophe are escaped in every field of a Vega-Lite spec. Drawn with plain and with awkward names, all chart types come out the same; a double quote or a backslash in a name still fails inside Vega-Lite, and so does a box plot with an apostrophe.

### C-20261230-1 · 2026-12-30 · Histogram: bars that fit rounded values (1.11.0)
- because: R-20261230-1
- files: scripts/cw.py (_bars, build_vega_lite, build_matplotlib, build_observable_plot), tests/test_cw.py (RoundedValueTests), kb/charts/histogram.md
- The builder left the bars to each library. (The check of 2026-12-30 also found that Vega-Lite could still draw the last two bars as one, in 127 of 1,500 random columns; now in none.) It now sets the edges itself for values with a rounding step, and leaves fine values and plotly.js, which looks at the step on its own, as they were.

### C-20261222-5 · 2026-12-22 · Data report names forecasts and filled-in values (1.10.0)
- because: R-20261222-3
- files: scripts/cw.py (_filled_runs, _counter_with_gaps, _modelled_values, data_checks), tests/test_cw.py (ModelledValueTests), SKILL.md (Step 2), README.md, RESEARCH.md
- Two new warnings in `CW data`. Thresholds (5 rows per stretch, 5 filled rows per series, a step of 20 times the last printed digit) are set by hand.
- Repaired in review, each with a test that fails on the first version: the time on long flat or slow columns grew with the square of the rows, a counter with missing numbers was called filled-in, and quarters and slash dates after today were not named.

### C-20261222-4 · 2026-12-22 · `cw.py render` keeps the user's files and says when it failed (1.9.0)
- because: L-008 `temp-file-named-after-the-source`
- files: scripts/cw.py (cmd_render, cmd_build, main, _rewrite, _why), tests/test_cw.py (eight tests), references/build-and-verify.md (Verify)
- Found while checking 1.9.0 with the real renderers: the source file was gone after a render that had failed and still ended with exit code 0. All eight tests fail on the code before the change.

### C-20261222-3 · 2026-12-22 · Mermaid pages follow the versions the hosts run; recipes that named wrong columns
- because: R-20261222-2
- files: kb/targets/ (mermaid, vega-lite, plotly, chartjs, xlsx, pptx, gsheets, plantuml, observable-plot), kb/charts/ (donut, diverging-bar, line, slope, bar, column, grouped-bar, pie, radar, quadrant, sankey, treemap, venn, bubble, heatmap, histogram, strip and the pages with a plotly.js colour scale), kb/rules/choosing-a-target.md, references/build-and-verify.md (Pick the target, Build 1 to 3, Verify), SKILL.md (Maintenance), examples/
- Donut is native in Mermaid; the diverging bar is not a Mermaid chart any more. `bubble.md` and `heatmap.md` told readers to use `--size` and `--color`, which do not exist, `strip.md` had the two columns swapped, and 11 pages called a needed `--series` optional.

### C-20261222-2 · 2026-12-22 · `cw.py build`: the chart shows the data in every target
- because: R-20261222-2, L-007 `known-answers-and-pictures`
- files: scripts/cw.py (all builders, lint, render, help texts), dev/build_gallery.py (help texts), tests/test_cw.py (RightNumbersTests, HelpTests), tests/fixtures/lint/
- All targets: repeated rows are combined the same way (the last row or the first used to win in pies, heatmaps and others), scatter, bubble, box plot, histogram, strip and beeswarm keep every row (they were summed), an empty cell is a gap or is named in a note, the bubble's third column sets its size.
- Mermaid: numbers from a million up (written with an exponent, a syntax error), names of series, colours that can be seen on white, `--flag showData` on bars, a donut with a hole, notes on what it cannot draw.
- Vega-Lite: months, weekdays, quarters and "Week 10" stay in the order of the file; `2026-Q1` no longer gives an empty chart; dates no longer move by the time zone.
- Plotly: labels such as `10-11` are no dates; heatmaps run light to dark. Chart.js, PowerPoint, Excel and Google Sheets: areas and bars from zero. Google Sheets: a bar chart the API accepts. PowerPoint: the scatter script ended with an error. PlantUML: bars below zero stay in the picture, one colour per series, commas in labels. matplotlib: empty cells, bars side by side. Observable Plot: the connected scatter has its path.
- Lint: new warning `label-order`; `uneven-time` fails only on uneven steps. `render --in` takes a relative path. Missing `--y` or `--series` is said in one line. Every command and option has a help text.
- Proof: 18 of the 19 new tests fail on 1.8.0 when it is run with them, and the one that did not was rewritten until it did.

### C-20261222-1 · 2026-12-22 · Table builder, table lint with a fix, panels in order, one set of classes per map series
- because: R-20261222-1
- files: scripts/cw.py (build_table, lint_table, lint_markdown, lint_round7, lint_dashboard, both small-multiples builders), tests/test_cw.py (TableTests), kb/charts/table.md, kb/charts/small-multiples.md, kb/charts/choropleth.md, kb/targets/ (terminal, docx, xlsx, mermaid: What it can draw), kb/rules/selection.md (sections 1 and 5), references/build-and-verify.md (Build 2, Verify), SKILL.md (Step 3 to 5)
- `cw.py build --chart table` and `cw.py lint FILE.md --fix` are new. Building the small multiples and looking at them showed that `columns` was in the wrong place, in the builder and in the page's recipe. The `lost-cells` check does not come from the book: it came out of running the lint on real files and rendering a sample with GitHub.
- Checked by a second session on inputs of its own. Three public CSV files: 1,829 cells equal to pandas. 28 public wikis, 2,816 table rows rendered by GitHub: 2 lose text, the 2 the lint names. 60 public pages after `--fix`: 8,961 cells, no text changed but the restored rows. A sample of `number-left` read by eye: 28 of 30 right, the other two were version numbers.
- Fixed there: `panel-scales` fired on category axes (5 of its 6 hits in the official Vega-Lite examples were wrong, now 0); dates such as 9/1/2023 ran as text in a crosstab; a column named twice in `--y` was added twice; wide letters pushed a terminal column out of line; a measure that is printed as text because of one odd cell now says which cell.

### C-20261221-1 · 2026-12-21 · Plotly pages load plotly.js 4.3.1; target versions current
- because: R-20261221-1
- files: scripts/cw.py (HTML_PLOTLY), tests/test_cw.py, kb/targets/plotly.md, kb/targets/vega-lite.md, kb/targets/chartjs.md, kb/targets/mermaid.md, RESEARCH.md
- The pinned script tag predated two security fixes. The Vega, Chart.js and Mermaid pages got their current versions and what a hand-written page has to watch for.

### C-20261220-2 · 2026-12-20 · Chart gallery; three Vega-Lite recipes corrected; dot-plot slug in the builder
- because: user request (a gallery page for every chart type, with pictures, notes, recipes and formulas)
- files: examples/gallery/ (gallery.json, data/, src/), dev/build_gallery.py, tests/test_gallery.py, scripts/cw.py (build_vega_lite), tests/test_cw.py, kb/charts/sparkline.md, kb/charts/density.md, kb/charts/error-bars.md (Build: vega-lite; Notes)
- One example per chart type, 29 through `cw.py build` and 54 hand-written. Rendering the kb's own Vega-Lite recipes showed three that did not draw what they said (vl-convert 1.9.0): sparkline kept its axes, density stacked its areas, error bars sorted alphabetically. Each recipe is corrected with the reason beside it. The Vega-Lite builder takes `dot-plot` as well as `dot`.

### C-20261220-1 · 2026-12-20 · --log-y and --partial-from build flags
- because: user request (OpenAlex works per year: values span 150 thousand to 44 million, last year cut at the snapshot date)
- files: scripts/cw.py (build), references/build-and-verify.md (Build), tests/test_cw.py
- Log axis titled as such (Engebretsen and Kennedy 2020 ch. 12); partial period dashed through the forecast drawing with its own labels.

### C-20261218-1 · 2026-12-18 · Mermaid 13 noted as a browserless render route
- because: R-20261218-1
- files: kb/targets/mermaid.md (Render), skills/chartwright/RESEARCH.md (Open questions, Findings log)
- One line in the Mermaid target's Render section; cw.py and SKILL.md unchanged.

### C-20261205-1 · 2026-12-05 · Annotation budget in Verify
- because: harvest viz-sim-single-source (Aaryan1524/Visualize, MIT, method only); threewright 1.40.0 checks the same budget with `tw explain`
- files: references/build-and-verify.md (Verify)
- At most two callouts per panel or step, repulsion plus clamp placement, callout numbers from the same data as the marks.

### C-20261121-1 · 2026-11-21 · Round 7 book rules (Few 2006, Knaflic 2015, Cairo 2019, Abbott 2024, Dale 2016): ten lint warnings, a dashboard lint mode, a data report
- because: user request (book batch round 7, track 58)
- files: scripts/cw.py (lint_round7, lint_dashboard, lint --dashboard and several specs, data_checks), tests/test_cw.py (Round7Tests), tests/fixtures/lint (9 bad, 6 good), tests/fixtures/dirty.csv, references/build-and-verify.md (Build 1, Verify lint line, Hand-written D3), SKILL.md (Step 2), kb/rules/selection.md (meaningless zero, Few's dual-axis exception not adopted)
- All new checks are warnings. They stayed quiet on every existing fixture, but the thresholds are the readers' or authors' rules of thumb. `CW data` adds a `warnings` list; with `--strict` it exits 1 on bad dates or duplicate keys.

### C-20261120-1 · 2026-11-20 · Book rules from Cairo 2013, Knaflic et al. 2024 and Engebretsen and Kennedy 2020: nine lint warnings, two pick cautions, three build flags
- because: user request (book batch 2026-11-20); R-20261120-1
- files: scripts/cw.py (lint_book_rules, pick_cautions, build --source/--forecast-from/--highlight-latest, column sort, small-multiples bars), tests/test_cw.py (five tests), tests/fixtures/lint/ (10 good, 9 bad specs), kb/rules/selection.md (sections 1, 2, 4, 6), kb/charts/choropleth.md (Accessibility, Build), references/build-and-verify.md (Build 6 and 8, Verify lint line and makeover check), SKILL.md (Step 3 to 5 build line), RESEARCH.md
- Lint warnings `not-normalized`, `line-over-categories`, `forecast-as-actual`, `legend-single-series`, `angled-tick-labels`, `unsorted-bars`, `source-in-image`, `log-axis-unexplained`, `caveat-in-tooltip-only`; pick cautions `precision-on-area` and `map-not-needed`. All warnings (book rules, unverified). The builder now sorts nominal column charts whose labels have no order, and small multiples over unordered categories draw bars, because the new lint caught the builder's own line-over-categories output. `small-data` now sees line marks inside layers.

### C-20261119-2 · 2026-11-19 · Ware 2012 colour checks in `lint` and rules
- because: user request (books round 6, track 53)
- files: scripts/cw.py (lint), tests/test_cw.py (test_ware_colour_checks), kb/rules/selection.md (section 4), references/build-and-verify.md (Verify lint line), references/document-charts.md (What not to do)
- Three lint warnings: `low-contrast-mark` only for small marks (bars at 2.6:1 read fine, so they are left out), `heavy-fill` at HSV saturation over 0.85 and L* under 50 (reader-set), `rainbow-scale`. Selection gains light fills, 3:1 for marks, highlight outside the hull, level caps and the hue-cycling lightness scale; document charts gain one mapping per document.

### C-20261119-1 · 2026-11-19 · `cw.py lint` and book rules from Tufte 2001 and Munzner 2014
- because: user request (books round 6, track 46); L-006
- files: scripts/cw.py (lint), tests/test_cw.py (LintTests), kb/rules/selection.md (sections 1 to 4), references/build-and-verify.md (Build 7-8, Verify lint line), references/document-charts.md (What not to do), SKILL.md (Step 6)
- `lint` checks a Vega-Lite spec for lie factor, uneven time, area scale, hue for order, false order, integral channels, colour budget, red-green pair, greyscale collapse, heavy grid, small data, no comparison, all caps and tall time series. The 10 L* grey gap, the #ccc grid and the 20-number table line are thresholds the reader set, so they only warn. Selection gains expressiveness, lookup to table, area-scaled icons, real date spacing, deflated money, "compared with what" and the network rule; build gains Tufte defaults and Munzner latency classes.

### C-20261106-1 · 2026-11-06 · Host lines: Obsidian 1.15 draws with Pele; floor stays 11.13
- because: R-20261106-1
- files: kb/targets/mermaid.md, kb/rules/choosing-a-target.md, kb/charts/treemap.md, kb/charts/venn.md, kb/index.json

### C-20261023-1 · 2026-10-23 · Refresh: Flint target list corrected; Obsidian Pele, Chart.js 4.6 and download figures recorded
- because: R-20261023-1, R-20261023-2, R-20261023-3, R-20261023-4
- files: SKILL.md (Step 3 to 5: Flint sentence), RESEARCH.md (Current understanding: targets and agent practice; Open questions; Search plan: Subject forum line, Testing; Findings log)
- Flint 1.0 also returns PNG, SVG and Image-Charts URLs, so the "only" list in SKILL.md was widened while keeping its missing Mermaid, Markdown and PowerPoint targets. Obsidian 1.15 Catalyst's switch to Pele, Chart.js 4.6.1 and the antvis version correction (0.9.10) are recorded in RESEARCH.md; the portable Mermaid floor is unchanged until 1.15 is public.

### C-20261017-1 · 2026-10-17 · Mermaid treemap and venn version claim corrected
- because: chartwright-curate:R-20261017-1 (Mermaid release notes)
- files: RESEARCH.md (Current understanding: targets; Open questions)
- The targets line said 12.0.0 added treemap and venn; the release notes put treemap in 11.8.0, venn-beta in 11.13.0 and wardley in 11.14.0. The knowledge base was corrected in the same change (chartwright-curate C-20261017-1). SKILL.md unchanged.

### C-20261014-1 · 2026-10-14 · Refresh: versions rechecked, vendor-forum lines added to the search plan
- because: R-20261014-1, R-20261014-2, R-20261014-3
- files: RESEARCH.md (Current understanding: targets and agent practice; Open questions; Search plan: Subject forum line, Tooling registry and download lines; Findings log)
- Mermaid 12.2.0, Vega-Lite 6.5.0, plotly.js 4.1.2 and kaleido 1.5.0 recorded, ApexCharts' official MCP server noted, and the vendor forums named with URLs as the refresh procedure requires. SKILL.md unchanged apart from its Maintenance due date.

### C-20261004-1 · 2026-10-04 · Pin the Mermaid CLI that npx runs; Privacy section and listing links for the Claude directory
- because: user request (list chartwright in the Claude directory); the directory's checklist wants every package a launcher runs pinned to an exact version
- files: scripts/cw.py (`MERMAID_CLI` constant, used by `render --target mermaid` and `doctor`), README.md (Privacy), .claude-plugin/plugin.json (documentationUrl, supportUrl, privacyPolicyUrl, version 0.8.4)
- `npx --yes -p @mermaid-js/mermaid-cli mmdc` became `@mermaid-js/mermaid-cli@12.0.0`, so a render runs the same code every time; verified with a real render to SVG through npx on Windows and the 45 cw.py tests.

### C-20261003-2 · 2026-10-03 · Learning IDs renumbered to the protocol's L-NNN form; Hypothesis added
- because: evergreen lint on 2026-10-03 (a learning ID defined twice and one learning missing its Hypothesis); the protocol's ID pattern is `L-` plus three or more digits, so date-style IDs collapse to their date
- files: LEARNINGS.md (Active: L-001, L-002, L-003, each with a Former ID line; Hypothesis added to L-002), TESTS.md (T-20260918-3, T-20260918-1 `led to:`), CHANGELOG.md (C-20260918-8 `because:`)
- Date-style 20260918-1 became L-001, 20260918-3 became L-002, 20260927-1 became L-003. Old IDs in ai-docs/log.md are left as written (append-only log).

### C-20261003-1 · 2026-10-03 · Point to Flint as an optional compiler after the type is picked
- because: R-20261003-2
- files: SKILL.md (Step 3 to 5: one sentence; Maintenance: next due), RESEARCH.md (Current understanding, Open questions, Search plan)
- Flint is named as an option for users who already run its MCP server, with its target limits, and with type selection staying in Step 2. Nothing installed or delegated.

### C-20260926-1 · 2026-09-26 · Description rewritten to stand apart from chartwright-curate
- because: user request; the context-health selection check scored the two descriptions at TF-IDF cosine 0.77 (near-duplicate) and flagged both as over 1,024 characters; T-20260926-1; plugin 0.8.2
- files: SKILL.md (frontmatter `description` only; body unchanged)
- The first sentence now states the job ("Builds a chart or graph from data in the place it will be read"), then targets, then one "Use when" clause with the chart words, then one "Not for" clause. 1,523 to 970 characters. Kept: chart, graph, plot, visualize, histogram, heatmap, sankey, treemap, sparkline, dashboard, 'bar chart of sales by region', 'visualize this CSV', 'show this as a', 'make a figure', 'diagram of the numbers', which-chart questions, charts added to a report, README, slide or artifact, the refresh phrases, and the pointers to chartwright-curate, dataviz and graphify and to diagrams with no data. Dropped as redundant: 'pie of the budget' (covered by the chart words and the bar-chart example), 'what chart for survey answers' (covered by "asks which chart fits a question" and the drop-off example), 'put a chart in the README' (covered by "charts added to a ... README"), the word "visualization" (same stem as visualize), "document" and "dashboard" as destinations (report and artifact remain; dashboard stays as a chart word), and the knowledge-base detail (when-to-use, when-not, substitutes, caveats), which the body carries. 'a line graph with time as x and price as y' became 'line graph of price over time'.

### C-20260918-12 · 2026-09-18 · The index the skill reads first now links every entry
- because: user request (the knowledge base is also read by a person in Obsidian and on GitHub; unlinked slugs left 99 entries as orphans in the graph); plugin 0.8.1
- files: scripts/cw.py (`cmd_index`), kb/INDEX.md (regenerated), tests/test_cw.py, README.md
- Step 1 of SKILL.md is unchanged: read `kb/INDEX.md` once; the slug is now the link text, `cw.py show <slug>` works as before.

### C-20260918-11 · 2026-09-18 · Untested-platform rule
- because: user request (the plugin was only tested on one Windows PC; other users should be told what is unproven and asked whether to test and document it)
- files: SKILL.md (Step 3 to 5 lead-in), references/build-and-verify.md (new section "Untested targets and platforms"), kb/targets/*.md (`tested:` frontmatter), kb/SCHEMA.md, scripts/cw.py (index and targets show the status; `cw.py tested` records a result), README.md ("Tested where")
- The skill now checks the target's `tested:` list against the platform, warns in one line and asks before continuing; results are recorded so the next user on that platform is not asked again.

### C-20260918-10 · 2026-09-18 · Plotly and matplotlib compositions; wide-form dumbbell
- because: HANDOFF next step 2 (the last builder gap this machine can close)
- files: scripts/cw.py (_two_ends, build_plotly waterfall/dumbbell/bullet, build_matplotlib waterfall/dumbbell/bullet, _vl_composed dumbbell fold), kb/charts/{waterfall,dumbbell,bullet}.md (recipe lines; plotly support native for dumbbell and bullet), references/build-and-verify.md, tests/fixtures/dumbbell.csv, tests/test_cw.py
- Plotly uses its native waterfall trace; matplotlib stacks floating bars. Both dumbbells and bullets rendered and checked.

### C-20260918-9 · 2026-09-18 · `--y2` and four more Vega-Lite compositions
- because: HANDOFF next step 2 (builder gaps) after the 0.5.0 release
- files: scripts/cw.py (_Y2, _vl_composed bullet/range-band/connected-scatter/bump, build_observable_plot y2 marks, build --y2), kb/charts/{bullet,range-band,connected-scatter,bump}.md (vega-lite recipe line), references/build-and-verify.md (column roles, builder coverage), tests/fixtures/{bullet,band,connected,bump}.csv, tests/test_cw.py
- A second numeric column was the missing role for targets and bounds; the four compositions were rendered and inspected (band y-axis no longer starts at zero; bump rank axis runs 1..n).

### C-20260918-8 · 2026-09-18 · Fixes from the README and Word fresh-session runs
- because: T-20260918-3 (two evergreen-tester runs from a neutral directory), L-002 (was date-style 20260918-3)
- files: scripts/cw.py (_hoist_globals, build_mermaid y-axis range, build_vega_lite bar sort, GENERIC words and magnitude synonyms in pick, mermaid render cleanup), references/build-and-verify.md (Word row now points at the `docx` target), tests/test_cw.py
- `cw.py pick ... --json` now works with the flag in either position; Mermaid bars carry `0 --> max`; the Vega-Lite bar is sorted by value; "how long does each take" picks bar, not beeswarm; the Word destination has a route instead of a bare "PNG path for documents".
- Also: Vega-Lite temporal axes with first-of-month dates get `tickCount: month` and `%b %Y` labels (T-20260918-4 outcome-1 had to hand-edit fortnightly ticks).

### C-20260918-7 · 2026-09-18 · Targets plantuml, d2, observable-plot, gsheets, docx
- because: HANDOFF next step 2 (remaining targets); research R-20260917-2 plus primary-source checks on 2026-09-18 (plantuml.com/chart-diagram, d2lang.com shapes, npm registry for Plot 0.6.17, Sheets API charts reference)
- files: scripts/cw.py (build_plantuml, build_d2, build_observable_plot, build_gsheets, build_docx, HTML_PLOT, render branches), kb/targets/{plantuml,d2,observable-plot,gsheets,docx}.md, every kb/charts file (five support lines; 14 plantuml, 4 d2, 51 observable-plot, 21 gsheets recipes), kb/rules/choosing-a-target.md, references/build-and-verify.md, tests/test_cw.py
- Sixteen targets. D2 is recorded honestly as a diagram language with `none` for every data chart so the chooser can refuse it. The docx render was proven end to end (word/media/image1.png in the zip).

### C-20260918-6 · 2026-09-18 · Targets xlsx and gdocs
- because: HANDOFF next step 2 (remaining office targets) and the user's Google Docs test request
- files: scripts/cw.py (build_xlsx, render xlsx), kb/targets/{xlsx,gdocs}.md, every kb/charts file (support lines; 21 xlsx recipes), kb/rules/choosing-a-target.md, references/build-and-verify.md, tests/test_cw.py
- Excel: openpyxl script writing the data sheet and a native chart (rendered and tested). Google Docs: no chart API, so the target documents the three image routes; verified by creating a Doc from HTML with QuickChart images through the Drive connector (image embedding to be confirmed visually by the user).

### C-20260918-5 · 2026-09-18 · SKILL.md slimmed to a router; detail moved to references/
- because: user request (keep the main file small; load detail only at the step that needs it), evergreen protocol budget rule
- files: SKILL.md, references/build-and-verify.md, references/document-charts.md
- Steps 2a and 3 to 5 now live in two reference files; SKILL.md keeps the outcome, freshness, classification, pick steps and pointers (about 6 KB).

### C-20260918-4 · 2026-09-18 · Targets echarts, pptx, quickchart
- because: HANDOFF next step 2; research R-20260917-2 already covered all three
- files: scripts/cw.py (build_echarts, build_pptx, build_quickchart, HTML_ECHARTS, render pptx/echarts), kb/targets/{echarts,pptx,quickchart}.md, every kb/charts file (support lines and recipes), kb/rules/choosing-a-target.md, tests/test_cw.py
- ECharts option JSON with a standalone page; python-pptx script producing an editable native chart; QuickChart URL wrapping the Chart.js config. Verified: pptx deck written (34 KB), QuickChart live fetch returned image/png.

### C-20260918-3 · 2026-09-18 · Terminal target, composed Vega-Lite recipes, named Mermaid series
- because: HANDOFF next steps 2 to 4 (user asked to continue); fresh-session trigger run T-20260918-2
- files: scripts/cw.py (build_terminal, _vl_composed, namedSeries flag, UTF-8 stdout), kb/targets/terminal.md, every kb/charts file (terminal support line; nine terminal recipes; seven vega-lite recipes), kb/rules/choosing-a-target.md, SKILL.md Step 3, tests/test_cw.py
- Sixth target `terminal` (block sparkline and block bars); `cw.py build` now composes dumbbell, slope, waterfall, calendar-heatmap, diverging-bar, stacked-bar-100 and small-multiples in Vega-Lite; `--flag namedSeries` emits Mermaid `xychart` with a legend.

### C-20260918-2 · 2026-09-18 · Builder sums duplicate x values (new --agg sum|mean|none)
- because: T-20260918-1 action-1 (a bar of sales by region kept only the last product row per region)
- files: scripts/cw.py (_series_split, cmd_build), tests/test_cw.py
- Rows sharing an x value within a series are aggregated (sum by default, note on stderr); `--agg none` restores raw rows.

### C-20260918-1 · 2026-09-18 · Chooser: exact-word chart names, funnel and budget synonyms
- because: first dry runs of `cw.py pick` (session log 2026-09-17); "signup steps" named the step chart and "budget" routed to sankey
- files: scripts/cw.py (cmd_pick, SYN), kb/charts/funnel.md (goals), tests/test_cw.py (PickTests)
- Chart names match as exact words (plurals only for multi-word or long names); `drop-off`, `signup`, `checkout` map to stages; `budget` maps to part-to-whole and magnitude. Two regression tests added.

### C-20260917-1 · 2026-09-17 · Created as an evergreen unit
- because: user request
- files: SKILL.md, RESEARCH.md, LEARNINGS.md, evergreen.json (skills: also TESTS.md and evals/evals.json)
- Initial version. Tier `fast`, interval 14d. See R-20260917-1 for the research basis; the first test run, for a skill, is logged in TESTS.md.
