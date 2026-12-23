# Log

Append-only. Newest at the bottom. One entry per working session.

## 2026-09-17: plugin created

- Asked for: the ultimate chart/graph plugin: knowledge base of chart types (when, excels, when not, notes, build per target), evidence-based selection, novel-request research that improves the base, evergreen, tests, versioning, cross-platform token-saving scripts, a repo (private at first, made public 2026-09-18).
- Decisions: name `chartwright`; targets mermaid, vega-lite, plotly, chartjs, matplotlib for 0.1; full evergreen. See `ai-docs/decisions/`.
- Research: two parallel web research passes (taxonomy and evidence; libraries and targets) saved under `ai-docs/research/`.
- Built: schema, five target files, rules (selection, evidence, choosing a target), the `cw.py` CLI with launchers, 23 unit tests, two skills with evergreen scaffolding, README/AGENTS/CLAUDE docs. Knowledge base chart files authored by five parallel agents from the research and an exemplar (`kb/charts/line.md`).
- Verified: build and render to all five targets on Windows (Vega-Lite PNG/SVG via vl-convert 1.9.0, matplotlib 3.11.2 PNG, Plotly and Chart.js pages, Mermaid text).
- Learned: `cw.py` module-level state (`_problems`, `_FLAGS`) leaked between in-process calls; both now reset per command (caught by the tests).

## 2026-09-18: knowledge base completed, chooser tuned

- Two authoring agents stopped at the monthly spend limit (reset 03:30 Chicago); the three missing files (density-2d, correlogram, quadrant) were written directly and tile-grid-map's bad `also:` entry fixed. Knowledge base: 82 charts, 5 targets, `--strict validate` clean, INDEX.md 14 KB against 449 KB of chart files (32x smaller).
- Chooser fixes from dry runs: exact-word name matching (the plural rule made "steps" pick the step chart), funnel goals extended, budget synonym corrected. Tests: 25 passing.
- Installed `chartwright@local-marketplace` at user scope; registered in the local marketplace manifest.

## 2026-09-18: first real use — line chart from a CSV

- Asked for: "make a line graph with time as x and price as y from tests/fixtures/prices.csv".
- Note: the `chartwright` skill was not resolvable via the Skill tool in this session (`Unknown skill: chartwright`, also tried `chartwright:chartwright`) despite the plugin being installed on disk at this path and referenced by `AGENTS.md`/`CLAUDE.md`. Proceeded by following `skills/chartwright/SKILL.md` and `AGENTS.md` manually with the `cw.py` CLI.
- Workflow run: `cw.py data tests/fixtures/prices.csv` (shape `time,q`, 6 rows) → `cw.py pick --question "line graph with time as x and price as y" --shape time,q` (top pick `line`, score 16.0, named in request) → `cw.py show line --section when not substitutes` (fits: continuous measure over ordered time, few points, no dual-axis or category issues) → `cw.py build --chart line --target vega-lite --data tests/fixtures/prices.csv --x date --y price --title "Price over time" --out examples/prices/price-line.vl.json` → `cw.py render --target vega-lite --in examples/prices/price-line.vl.json --out examples/prices/price-line.png`.
- Built: `examples/prices/price-line.vl.json` (Vega-Lite spec) and `examples/prices/price-line.png` (rendered chart), viewed and confirmed correct (clean upward-then-down trend, Jan–May 2026, no label collisions).
- Target chosen: `vega-lite` → PNG, since no destination medium was stated in the request and PNG is a safe, viewable default; `vl_convert` was confirmed available via `cw.py doctor`.
- Learned: this is the first real end-to-end use of the plugin outside its own tests (matches HANDOFF next-step #1), and it surfaced that the skill is not currently registered/discoverable by the Skill tool in a fresh session even though the plugin directory and marketplace registration exist — worth checking plugin/marketplace registration health.

## 2026-09-18: note on line chart

- Added a curation note to `kb/charts/line.md` via `cw.py note line "prefer end labels over a legend when there are three series or fewer"`. Preference note only, no guidance section changed, so no `CHANGELOG.md` entry per the chartwright-curate skill's Step 4. `--strict validate` and `index` both re-run clean after (82 charts, 5 targets).

## 2026-09-18: note on pie chart

- Added a curation note to `kb/charts/pie.md`: two-slice pies are fine when the question is whether one part is a majority; don't downgrade to a single stat or bar just because there are only two slices. Equivalent to `cw.py note pie "..."` (edited directly, same dated-bullet format). Preference/clarification note only, no guidance section changed, so no `CHANGELOG.md` entry per the chartwright-curate skill's Step 4. `--strict validate` re-run clean after (82 charts, 5 targets).

## 2026-09-18: bar chart from CSV, mermaid target, into examples/

- Asked for: "build a bar chart of sales by region from tests/fixtures/sales.csv and write it as a mermaid block into examples/sales-by-region.md".
- Note: same as the prior session, the `chartwright` skill did not appear in this session's available-skills listing (installed plugin, but not offered via the Skill tool). Followed `AGENTS.md` → `skills/chartwright/SKILL.md` manually with the `cw.py` CLI.
- Workflow run: `cw.py doctor` (mmdc absent but node/npx present; vl_convert and matplotlib present) → `cw.py data tests/fixtures/sales.csv` (shape `n,n,q`: region, product, sales) → `cw.py pick --question "bar chart of sales by region" --shape n,q` (top pick `bar`, score 14.5, named in request) → `cw.py show bar --section when not substitutes` (fits: one quantity per category, magnitude comparison; bar's own "when not" list warns against a truncated baseline).
- Data issue found and fixed: `tests/fixtures/sales.csv` has two rows per region (one per product); `cw.py build --chart bar --target mermaid --data tests/fixtures/sales.csv --x region --y sales ...` silently kept only the last row per x-category (North 80, South 130, East 70) instead of summing — it dropped product A's sales entirely rather than aggregating or warning. Worked around by aggregating region totals with a small script into a temp CSV (North 200, South 225, East 130) and rebuilding from that; `cw.py build` itself does not accept an aggregation flag (checked `--help`). This is a CLI gap worth flagging to `chartwright-curate` or a CLI fix: `build` should sum (or refuse with an error) on duplicate x values rather than silently overwriting.
- Built: `examples/sales-by-region.md` (mermaid `xychart-beta` fenced block, title "Sales by region", bars 200/225/130) and `examples/sales-by-region.png` (rendered via `cw.py render --target mermaid`, using the node/npx mermaid-cli path since no local `mmdc`) for verification — viewed and readable, but the y-axis is auto-scaled from ~130 rather than 0, a truncated-baseline mermaid `xychart-beta` default that this CLI does not currently override; worth a note on the mermaid target file or bar chart file.
- Target chosen: `mermaid`, since the destination was an existing `.md` file and the request explicitly said "mermaid block".

## 2026-09-18: line chart eval-trigger check — skill now resolves via Skill tool

- Asked for: "make a line graph with time as x and price as y from tests/fixtures/prices.csv, output a mermaid block to examples/eval-trigger.md" (filename suggests this was a trigger check for the skill itself).
- Note: unlike the three prior sessions logged above, `Skill({skill: "chartwright:chartwright"})` resolved and loaded `SKILL.md` normally this time — the skill appeared in this session's available-skills listing. Whatever caused the earlier "Unknown skill: chartwright" appears to have been session-specific rather than a persistent registration problem; worth treating HANDOFF next-step #0 as lower priority now, though not proven fixed until it's seen failing-then-passing within one session.
- Workflow run: `cw.py data tests/fixtures/prices.csv` (shape `time,q`, 6 rows, column `date`) → matched `kb/INDEX.md` row for `line` (shape `time,q`, series cap 5, core) directly since the request named the chart type → `cw.py show line --section not` (no misuse: single series, ordered time, continuous measure, only 6 points) → `cw.py build --chart line --target mermaid --data tests/fixtures/prices.csv --x date --y price --title "Price over time" --out examples/eval-trigger.md`.
- Built: `examples/eval-trigger.md` (mermaid `xychart-beta` fenced block, title "Price over time", line 100/104/101/110/115/112 across Jan–Jun 2026). Rendered via `cw.py render --target mermaid` (node/npx path, no local `mmdc`) to a scratch PNG to confirm no syntax errors or label collisions, then deleted the scratch render — only the `.md` block was kept, matching the request.
- Target chosen: `mermaid`, since the request explicitly said "output a mermaid block" and the destination was a `.md` file.

## 2026-09-18: pie chart from CSV, vega-lite/PNG target, for a slide deck

- Asked for: "make a pie chart of sales by region from tests/fixtures/sales.csv for a slide deck, save it as examples/sales-pie.png".
- Note: same recurring issue as prior sessions — the `chartwright` skill was not resolvable via the Skill tool (`Unknown skill: chartwright`) even though the plugin is installed on disk here and referenced by `AGENTS.md`/`CLAUDE.md`; the sibling `chartwright-curate` skill was also absent from the listing. Followed `AGENTS.md` → `skills/chartwright/SKILL.md` manually with the `cw.py` CLI. No curation was needed this time (pie and vega-lite already in the knowledge base), so `chartwright-curate` was correctly not invoked.
- Workflow run: `cw.py doctor` (vl_convert 1.9.0, matplotlib 3.11.2 present) → `cw.py data tests/fixtures/sales.csv` (shape `n,n,q`: region, product, sales) → `cw.py show pie --section not` (3 regions, under the 5-slice cap; no misuse) → aggregated `tests/fixtures/sales.csv` by region into `examples/sales-by-region.csv` (North 200, South 225, East 130) since `cw.py build` does not sum duplicate x-categories (same known CLI gap logged in the prior bar-chart session) → `cw.py build --chart pie --target vega-lite --data examples/sales-by-region.csv --x region --y sales --title "Sales by region" --out examples/sales-pie.vl.json` → `cw.py render --target vega-lite --in examples/sales-pie.vl.json --out examples/sales-pie.png --scale 2`.
- Built: `examples/sales-by-region.csv` (aggregated source data), `examples/sales-pie.vl.json` (Vega-Lite spec), `examples/sales-pie.png` (rendered chart, 2x scale for print/slide use) — viewed and confirmed correct: three cleanly separated slices (North/South/East) sized to 200/225/130, titled "Sales by region", legend labeled by region, no collisions.
- Target chosen: `vega-lite` → PNG at 2x, per the skill's target rule for slides/documents.
- Learned: reaffirms the CLI aggregation gap (`build` should sum or refuse on duplicate x values) and the Skill-tool discoverability gap for both `chartwright` and `chartwright-curate` in this environment; both already noted in earlier entries.

## 2026-09-18: first eval run, 0.1.1

- Six evergreen-tester runs (one per case, sonnet): actions and decoys pass on evidence (files written through cw.py, correct skill chosen); trigger cases inconclusive because the Skill tool in this session never registered the plugin installed mid-session (L-20260918-1 in both skills).
- The action run exposed the duplicate-x overwrite in `cw.py build`; fixed with sum-by-default aggregation and `--agg` (C-20260918-2). Version 0.1.1 tagged and pushed; evergreen state now points at the installed plugin's protocol.

## 2026-09-18: second note on pie chart

- Added a curation note to `kb/charts/pie.md`: label slices directly, never with a legend. Equivalent to `cw.py note pie "..."` (edited directly, same dated-bullet format). Reinforces the existing "When not to use" and "Accessibility" guidance on the same file with an explicit standalone rule. Preference/clarification note only, no guidance section changed, so no `CHANGELOG.md` entry per the chartwright-curate skill's Step 4. `--strict validate` re-run clean after (82 charts, 6 targets).

## 2026-09-18: next steps, 0.2.0

- Fresh-session evals through `claude -p`: chartwright triggers (Skill call in trace) and ignores a sequence-diagram decoy; chartwright-curate triggered only from a neutral directory, because inside the repo AGENTS.md routes straight to the CLI (L-20260918-2).
- Builder: seven composed Vega-Lite recipes (dumbbell, slope, waterfall, calendar-heatmap, diverging-bar, stacked-bar-100, small-multiples), all rendered and checked visually; `--flag namedSeries` for Mermaid 11.16+; new `terminal` target with block sparklines and bars (UTF-8 forced on Windows consoles). 29 tests pass; 82 charts and 6 targets validate. Tagged v0.2.0.

## 2026-09-18: 0.3.0, nine targets, router skills, public repo

- Document path proven from a fresh session on `examples/report/quarterly-summary.md`: the skill fired, extracted prose numbers to a CSV, and placed four Mermaid charts next to their claims with the claim as title.
- Three targets added with builders and tests: `echarts` (option JSON plus page), `pptx` (python-pptx script producing an editable chart; a 34 KB deck rendered), `quickchart` (Chart.js config as a URL; live fetch returned image/png). Support lines and recipes were inserted across all 82 chart files by a table-driven script, which is the cheap way to add a target.
- Both SKILL.md files rewritten as short routers (about 5 KB each) that point at `references/` files read only at the step that needs them, per the evergreen budget rule and the user's request.
- Privacy scan before going public: removed the one absolute user path from HANDOFF; no emails, tokens or machine names in tracked files. Repository visibility set to public.

## 2026-09-18: 0.4.0, Excel and Google Docs

- Google Docs test: the user's Drive has no numbers-heavy Doc, so a test Doc was created from HTML (the Q2 summary with two QuickChart image URLs) through the Drive connector. The connector's text view cannot show images, so visual confirmation is left to the user. Recorded as the `gdocs` target: Docs has no chart API; images via HTML import, Docs API `insertInlineImage`, or manual insert.
- `xlsx` target: openpyxl script (data sheet plus native chart), builder for 14 types, render branch, test. A stacked bar workbook rendered in the test suite.
- Gotcha recorded: a patch script that writes another Python file must not double-escape newlines; the first xlsx wiring pass silently did nothing until rewritten with real newlines.
- Context note: this session reached about 45% of the window; a fresh session should pick up from HANDOFF.md.

## 2026-09-18: 0.5.0, sixteen targets, real README and Word runs, full eval suites

- Step 1 (real destinations, neutral folder): `claude -p` launches were refused by this session's permission classifier, so both runs used the evergreen-tester agent with the neutral `Ai` folder as working directory. README run: the skill fired first, extracted two numeric claims from `another project's README` (size presets in kilopixels; minutes per clip by quality) into CSVs under `docs/charts/`, built two Mermaid bars with `cw.py`, rendered both through npx mmdc, inspected the SVGs and placed the blocks with captions. The original README is backed up in the session scratchpad. Word run: the skill fired first, then the docx skill; PNG at 2x from Vega-Lite; sales-summary.docx (60 KB) with the picture in `word/media/`, caption and a data table, written with python-docx because the docx skill's npm package was absent.
- Gaps those runs exposed, all fixed (C-20260918-8): `--json` only worked before the subcommand; `pick` ranked beeswarm above bar because "each" matched "each country"; Mermaid bars autoscaled from 130 instead of 0; `render --target mermaid` left `.mmd.mmd` files; the references had no Word route; the Vega-Lite bar was unsorted.
- Step 2 (targets): `plantuml` (`@startchart`, verified against plantuml.com on 2026-09-18: bar, line, area, scatter, no pie), `d2` (verified: no data charts; network and tree only, `none` elsewhere so the chooser can refuse), `observable-plot` (0.6.17 per npm; snippet plus page with d3 and Plot UMD from jsdelivr), `gsheets` (values plus `addChart` request, spec shapes from the Sheets API reference), `docx` (python-docx script rendering the Vega-Lite PNG in memory; render proven end to end). Wired into all 82 chart files by a table-driven script (support level per chart, recipe template for builder charts, hint dict for hand-written ones). 16 targets validate; 41 tests pass.
- Step 3 (evergreen-test, one run per case, tester agents from a neutral scratch folder): chartwright trigger-1/2/3 fired on the first tool call; decoy-1 went to chartwright-curate; decoy-2 (sequence diagram) used no skill. chartwright-curate trigger-1/2 fired first call; decoy-1 went to chartwright; decoy-2 went to graphify. Action and outcome cases: see TESTS.md entries T-20260918-4 (chartwright) and the curate run of the same date.
- Step 3 results: 7/7 chartwright, 6/6 chartwright-curate, all on evidence. The curate outcome run added `kb/charts/cycle-plot.md` (83 charts now) from nine dated sources.
- Gotcha repeated: a Python patch script that writes a Python file must not escape newlines (a test line broke the suite until rewritten with `chr(10)`).
- User preference saved to memory (not project-specific): name the full path the first time a file outside the current directory is mentioned in a reply.

## 2026-09-18: cycle plot added to the knowledge base (chartwright-curate)

- Researched the cycle plot (seasonal subseries plot, month plot) from Robbins 2008 (Perceptual Edge PDF), FPP3 section 2.5, statsmodels `month_plot`, R `monthplot` / `gg_subseries`, VizWiz and PolicyViz; recorded as R-20260918-1 in `skills/chartwright-curate/RESEARCH.md`. Origin Cleveland, Dunn and Terpenning 1978 (secondary citation only). No library among the sixteen targets draws it natively; only matplotlib via statsmodels counts as native.
- `kb/charts/cycle-plot.md` written (family change-over-time, evidence medium, popularity niche); `calendar-heatmap` Substitutes now links the slug. `cw.py --strict validate`: 83 charts, 16 targets, exit 0; `cw.py index` regenerated. Logged as C-20260918-4.
- Gotchas: the NIST e-Handbook page for the seasonal subseries plot (pmc4441) redirects to nist.gov/itl as of today, so it was not used as a source; WebFetch could not summarise the Perceptual Edge PDF but the saved PDF read fine with the Read tool.

## 2026-09-18: 0.6.0, --y2 compositions, chooser regression set

- Handoff next step 2: `--y2` added to `cw.py build`; Vega-Lite composes bullet, range-band, connected-scatter and bump; observable-plot gets range-band, timeline and dumbbell from the same flag. Rendered all four and fixed two things the pictures showed: the band's y-axis started at zero and the bump rank axis ran from 0. Fixtures bullet.csv, band.csv, connected.csv, bump.csv.
- Handoff next step 3: eight real questions probed against `pick`; all landed on the expected chart (donut edged pie for "share of revenue", acceptable). Seven locked as a regression test. 43 tests pass.
- Not done: live Sheets API send for `gsheets` (needs OAuth outside the connectors), PlantUML render (no local PlantUML), Observable Plot screenshot (no headless browser step); `namedSeries` auto-enable (needs host detection). Left in HANDOFF.
- Same session: evergreen refresh of the local-delegate skill (separate repo, see its RESEARCH.md R-20260918-*).

## 2026-09-18: 0.7.0, Plotly and matplotlib compositions

- Last builder gap the machine can close: waterfall (Plotly native trace; matplotlib floating bars), dumbbell (wide form via `--y2` in Vega-Lite, Plotly, matplotlib; long form kept) and bullet (Plotly overlay bars with a line marker; matplotlib barh plus `|` marker). All rendered and inspected. 44 tests pass.
- End of the road for this handoff: what remains needs a live Sheets API session, a PlantUML install or a headless browser, none on this PC. Next real work should come from real chart requests, and the evergreen refresh on 2026-10-01.

## 2026-09-18: 0.8.0, tested-where status and the ask-before-untested rule

- The maintainer's direction: no testing beyond Windows (maybe macOS), but others should try their platforms; the skill must say when a target is unproven in the user's environment and ask whether to continue and document it.
- Built: `tested:` frontmatter on all 16 targets (four `untested`; office and web-page targets flagged as rendered but not opened in the destination program), shown in INDEX.md and `cw.py targets`; `cw.py tested <slug> --platform <OS> "<proof>"` records a result; the rule in references/build-and-verify.md and a pointer in SKILL.md; curate path D2; README "Tested where".

## 2026-09-18: releases

- GitHub Releases created for v0.5.0 to v0.8.0 from the root CHANGELOG sections (tags had been pushed without releases since 0.4.0). AGENTS.md now lists `gh release create` as part of the version step.
## [2026-09-18] add | decision: The generated kb index links every entry
## [2026-09-18] index | rebuilt (3 entries)
## [2026-09-23] update | CLAUDE.md imports AGENTS.md with an @AGENTS.md line (Claude Code 2.1.277+ loads nothing from a prose pointer); .github/copilot-instructions.md kept as the Copilot pointer

## 2026-09-26: 0.8.2, skill descriptions separated

- Asked for: the context-health selection check scored chartwright and chartwright-curate at TF-IDF cosine 0.77 (near-duplicate) and both descriptions were over 1,024 characters. Fix without losing trigger coverage.
- Done: both descriptions rewritten (970 and 829 characters). chartwright leads with building a chart and keeps the chart words; curate leads with maintaining the knowledge base and lists no chart types. Each ends with one "Not for" clause. Trigger coverage mapping in the two skill changelogs (C-20260926-1).
- Verified: the check now scores the pair at 0.33 and neither is over the limit. 45 unit tests pass; `cw.py --strict validate` clean. `claude plugin eval` runs on native Windows: nine trigger and decoy cases, 9/9 (T-20260926-1). The cases now live in `evals/` at the plugin root.
- Learned: `claude plugin eval` accepts prompt.md cases with `tool_used` graders (`tool: Skill`, `input_match` regex, `min: 0` and `max: 0` for a must-not); it runs in a throwaway config, so only the plugin under test and built-ins are in the catalog. The similarity check reads the installed copy under `~/.claude/plugins/cache/local-marketplace/chartwright/<version>`, so it only sees a rewrite after the plugin is updated.

## 2026-10-03: 0.8.3, evergreen refresh of the chartwright skill

- Research (6 searches, 1 fetch, registry and gh checks): Mermaid 12.1.0 on 2026-10-02 (ELK feedback edges, packet bitOrder, error diagrams print the parse message; m 0.1). Flint (microsoft/flint-chart, MIT, about 4.3k stars, 0.5.1) is now a standalone compiler and MCP server from a semantic spec to Vega-Lite, ECharts, Chart.js, Plotly and Excel (m 0.4; pointed to in SKILL.md Step 3 to 5, not adopted). Everything else unchanged; host Mermaid versions still unknown; Chart.js 5 and vl-convert 2.0 still not out.
- Lint fix: the skill's learning IDs were date-style (L-20260918-1, -3), which the evergreen ID pattern reads as one ID; renumbered to L-001 to L-003, Hypothesis added to L-002. chartwright-curate has the same pattern (L-20260918-1 and -2), not touched in this refresh.
- Tests: `claude plugin eval` on a scratch copy, cw-* trigger and decoy cases 5/5 (T-20261003-1). Interval 14 to 9.3 days, next due 2026-10-13.
- Version 0.8.3 in plugin.json and the root CHANGELOG; no tag or GitHub Release made in this run (AGENTS.md asks for both after merge).
- 2026-10-04: 0.8.4 for the Claude directory: mermaid-cli pinned to 12.0.0 in cw.py (render verified through npx, 45 tests pass), README Privacy section, plugin.json listing links (documentationUrl points at the wiki being written by wikiwright), kb index regenerated; C-20261004-1. Tracker: m4bwav/package-modernization ai-docs/plans/2026-10-04-claude-directory-listings.md
- 2026-10-04: the plugin icon (icon.png in .claude-plugin) for the Claude directory (taken once at the first save; the maintainer picked the three bars from 4). Z-Image Turbo bf16, 9 steps, cfg 1, res_multistep/simple, seed 2340603098, prompt "flat vector app icon, bold simple shapes, minimal, centered single motif, thick clean outlines, high contrast, readable at small size, no text, no letters, no numbers, no words, square composition, three ascending rounded bar chart columns in warm orange, teal and cream on deep charcoal background"; white corners painted charcoal (38,40,45)
- 2026-10-04: GitHub wiki written with wikiwright (10 pages, wiki 63c3f7d; check, outputs 83/0, snippets, live pass); run record in ai-docs/notes/2026-10-03-wiki-run/. Follow-ups from the run: README new-chart horizon example fails (horizon exists); add python-docx to renderers and doctor; install section to add the HTTPS URL, gh skill (kb/ and scripts/ copied by hand) and the .github layout; "about 80" should be 83; pick always returns three so the curate hand-over never triggers; build does not check the slug; new-target stub lacks tested:; data reports dates in text order; --help overstates --json; HANDOFF still says 0.8.2
- 2026-10-05: 0.8.5: root plugin.json for GitHub Copilot CLI and the awesome-copilot external-plugin listing (keywords cut to 10, `chart.js` as `chartjs`); Copilot CLI 1.0.92 installs both skills, vally lint passes.

## 2026-10-14: evergreen refresh of the chartwright skill

- Research (4 web searches, 1 fetch, registry, npm-downloads, MCP-registry and gh checks): Mermaid 12.2.0 (mindmap colorBy depth, layout fixes), Vega-Lite 6.5.0 (EMA transform, tooltip filter, facet fixes), plotly.js 4.1.2, kaleido 1.5.0 (drops Python 3.8); none changes a SKILL.md claim or the Mermaid host floor (11.13, xychart-beta). mermaid-cli 12.0.0 is still the newest, so the cw.py pin is current. New tool: ApexCharts' official MCP server (apexcharts-mcp, in the MCP registry since 2026-10-07, about 2k npm downloads a week), noted only. Chart.js still 4.5.1, vl-convert still 2.0.0rc7, Flint still 0.5.1.
- Search plan gained vendor-forum lines with URLs (Mermaid Discussions, GitHub changelog, Obsidian, Plotly forum, Chart.js, Vega, ECharts).
- m 0.2, interval held at 9.33 days, next due 2026-10-23. RESEARCH.md R-20261014-1..3, CHANGELOG C-20261014-1, TESTS T-20261014-1 (cw-* trigger and decoy cases 5/5 with claude plugin eval 2.1.281 on a scratch copy).
- Left for chartwright-curate: kb/targets plotly.md, vega-lite.md, matplotlib.md `version_checked` lines lag by a patch or minor; cw.py loads plotly.js 4.1.1 from the CDN (4.1.2 is a patch).
- Learned: `evergreen.py checked` and `tested` rewrite evergreen.json with LF; this repo stores it CRLF, so convert back before committing or the diff covers the whole file.

## 2026-10-17: evergreen refresh of chartwright-curate

- Research by the evergreen-researcher agent (24 searches, 25 fetches) plus checks of Mermaid release bodies through gh and the Datawrapper post. m 0.5, interval 30 to 20 days, next due 2026-11-06; event flagged for VIS 2026 preprints (2026-11-14).
- Corrected: Mermaid treemap needs 11.8, venn-beta 11.13, wardley 11.14, not 12.0 (kb/targets/mermaid.md, treemap.md, venn.md; the chartwright skill's RESEARCH.md said the same and was fixed too). Both are within the GitHub and Obsidian floor; not yet tested on those hosts.
- Softened: dual-axis guidance (selection rule, line, grouped-bar, connected-scatter, evidence) after Muth 2026-07-23 reversed Datawrapper's 2018 warning and Datawrapper shipped the type.
- Added: Lee et al. 2026 channel-effectiveness line in kb/rules/evidence.md (preprint, medium).
- Search plan gained vendor-forum lines with URLs, the VIS programme page and blog index pages. Learning L-20261017-1: date a feature from release notes, not the docs page header.
- Version 0.8.6 in both plugin.json files and the root CHANGELOG; no tag or GitHub Release made in this run (AGENTS.md asks for both).
- Open: a `dual-axis` chart file (16 targets); arrow maps as a flow-map alias; read "Defaulting to Bar Charts" (VIS 2026) and consider a not-a-bar eval case for the chartwright skill; test treemap-beta and venn-beta rendering on GitHub.

## 2026-10-18: release 0.8.6

- Tag v0.8.6 and GitHub Release https://github.com/m4bwav/chartwright/releases/tag/v0.8.6 at master 8275525, after the 45 tests passed locally (this repo has no CI or release workflow; the release was made with `gh release create`).

## 2026-10-23: chartwright refresh

- Evergreen refresh of the chartwright skill (m 0.35). Obsidian 1.15.0 Catalyst replaces Mermaid with its own renderer Pele (Mermaid 12.1.0 syntax); the portable floor stays 11.13 until it ships publicly. Chart.js 4.6.1 released; Flint 1.0 adds PNG/SVG and Image-Charts (SKILL.md Flint sentence corrected); @antv/mcp-server-chart is 0.9.10 on npm, not 0.11.10. Open: test whether Pele renders headless in Node as a browserless Mermaid check.

## 2026-11-08

- Obsidian 1.15 test passed (the maintainer, screenshots): in Reading view xychart-beta with named series and an own-line %% note draws with an Alpha/Beta legend and no comment text (block A); the plain `xychart` keyword with named series also draws (B); the unnamed control draws without a legend (C). The 11.13 portable floor stays, because GitHub also sets it; named series are confirmed on Obsidian 1.15. Test note: evergreen-upkeep/chartwright-obsidian-test.md.

## [2026-11-09] release | 1.0.0: first stable release at the owner's request; version bump and changelog only, no behaviour change; suites passed before tagging

## 2026-11-11: Works with section

Added a README "Works with" section and a wiki Works-with page covering everscout, askwright, tokenwright, taken from the real handoffs in both plugins' skills (askwright and tokenwright added where they fit). Part of a cross-plugin pass on the maintainer's request that each pairing be described from both sides.

## [2026-11-14] update | README Works with: fractalwright (new public plugin), mirroring its own section

## [2026-11-17] update | 1.1.0: three book rules in the kb (preattentive, drill terms, ensemble histogram), unverified

## [2026-11-19] update | 1.2.0 (untagged): `cw.py lint` for Vega-Lite specs and Tufte/Munzner rules (books round 6 track 46)

## [2026-11-19] update | 1.3.0 (untagged): Ware 2012 lint warnings (low-contrast-mark, heavy-fill, rainbow-scale) and colour rules (books round 6 track 53). Contrast check limited to small marks so default bar palettes stay quiet.

## [2026-11-20] update | 1.4.0: book-rule lint warnings (9), pick cautions (2), build --source/--forecast-from/--highlight-latest from Cairo, Knaflic et al. and Engebretsen and Kennedy. Fixture set tests/fixtures/lint: 9/9 bad specs trip only their own code, 0 warnings on 10 good specs; 24 builder outputs gain only source-in-image. Builder fixes found by the new lint: column sort, small-multiples bars.

## [2026-11-21] update | 1.5.0 (untagged): round 7 book rules (track 58). Ten lint warnings, `lint --dashboard` cross-panel checks, `CW data` warnings, D3 notes. New fixtures: 9 bad trip only their code, 6 good stay clean; old fixtures and CSVs stay quiet. Dropped: excess-precision, area-for-quantity, status-by-hue, pct-points, quantile-bins, sparse-ticks, build-default changes, bullet and sparkline builder flags, kb/rules/dashboards.md (size budget; next round).
