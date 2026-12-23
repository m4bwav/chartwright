# Changelog: chartwright-curate

Every change to [SKILL.md](SKILL.md) and its companions, newest first, each with the reason. Reasons cite findings in [RESEARCH.md](RESEARCH.md) (`R-`), lessons in [LEARNINGS.md](LEARNINGS.md) (`L-`), and test runs in [TESTS.md](TESTS.md) (`T-`). State in `evergreen.json`. Protocol: the installed evergreen plugin (`protocol: "plugin"` in evergreen.json).

Entry shape: `### C-YYYYMMDD-n · date · one-line summary`, then `because:` (IDs or "user request"), `files:` (file and section), and a sentence on what changed. Cite section headings, not line numbers.

### C-20261215-1 · 2026-12-15 · pptx target: preview a deck through LibreOffice, and look at the exported file itself (1.7.0)
- because: a deck built without PowerPoint could not be looked at before it went out (method of https://github.com/icip-cas/PPTAgent, MIT)
- files: kb/targets/pptx.md (Render; Notes)
- A headless LibreOffice export, with its limit: it is not PowerPoint's renderer, so the rule asks for a look at the exported file too. Not tried here yet.

### C-20261117-1 · 2026-11-17 · Three book rules added to the knowledge base, all unverified
- because: R-20261117-1
- files: kb/rules/evidence.md (Perception studies; Practitioner guidance), kb/charts/histogram.md (When to use)
- One line on preattentive pop-out as the reason one highlight channel works, one on drill-down versus drill-through, one on showing an actual value against an ensemble as a histogram with one marked line. Sources: the book Exploratory Data Analysis (first two) and Volic's Making Democracy Count (third). Book rules, unverified: no check on our own tools agrees yet.

### C-20261017-4 · 2026-10-17 · Refresh: search plan, open questions, Maintenance due date
- because: R-20261017-5, R-20261017-4 and the refresh procedure (vendor-forum lines required in the plan)
- files: RESEARCH.md (Current understanding; Open questions; Search plan: Subject and Tooling; Findings log), SKILL.md (Maintenance only)
- The search plan names the vendor forums with URLs (Vega-Lite, Observable Plot, ECharts and Mermaid Discussions, Datawrapper blog and Academy, Flourish help center), the VIS programme page, the blog index pages and a working OpenAlex query; the MCP registry query moved to "visualization". Open questions: ECharts and pptx targets and the Datawrapper marimekko question resolved; dual-axis file, arrow maps and the VIS bar-bias paper added. SKILL.md body unchanged apart from its Maintenance due date.

### C-20261017-3 · 2026-10-17 · Evidence set gains the VIS 2026 channel-effectiveness revision
- because: R-20261017-3
- files: kb/rules/evidence.md (Perception studies)
- One line for Lee, Park, Chang and Seo 2026 (ranking shifts by task; position wins through its anchor; area best for pop-out), marked preprint and medium. The chart-type boundary paper (Han, McNutt and Isaacs 2026) went into RESEARCH.md Current understanding as the rule for alias against new file.

### C-20261017-2 · 2026-10-17 · Dual-axis guidance softened after Datawrapper reversed its stance
- because: R-20261017-2
- files: kb/rules/selection.md (4. Things to refuse or redesign), kb/charts/line.md (When not to use), kb/charts/grouped-bar.md (When not to use), kb/charts/connected-scatter.md (sources; When to use), kb/rules/evidence.md (Practitioner guidance)
- Two panels, indexing or a connected scatter stay the advice for trend and correlation questions; a dual axis with colour-keyed axes and labelled values is now acceptable when readers need the absolute levels of two measures on very different scales (Muth 2026). "Never a dual axis" became "never two bar series on two axes". The stale source URL in connected-scatter.md now points at the 2026 post. No new chart file yet (open question).

### C-20261017-1 · 2026-10-17 · Mermaid treemap, venn and wardley floors corrected
- because: R-20261017-1
- files: kb/targets/mermaid.md (frontmatter version_checked, last_verified, sources; What it can draw; Notes), kb/charts/treemap.md (Build: mermaid; Notes), kb/charts/venn.md (Build: mermaid; Notes), kb/INDEX.md, kb/index.json
- treemap needs Mermaid 11.8, venn-beta 11.13 and wardley 11.14, not 12.0, so treemap and venn are within the GitHub (11.16.1) and Obsidian (11.13) floor; not yet tested on those hosts. validate --strict and index clean, 45 unit tests OK.

### C-20261014-1 · 2026-10-14 · Target versions re-checked: plotly.js 4.1.2, Vega-Lite 6.5.0
- because: 2026-10-14 catalog refresh follow-up (targets one release behind)
- files: scripts/cw.py (plotly page template), kb/targets/plotly.md, kb/targets/vega-lite.md, kb/targets/matplotlib.md, kb/index.json, kb/INDEX.md
- The plotly page now loads plotly.js 4.1.2 (2026-10-05). version_checked lines updated for plotly.js 4.1.2 and kaleido 1.5.0, Vega-Lite 6.5.0 and vega-embed 7.3.0, bokeh 3.10.1; matplotlib 3.11.2 and plotly.py 7.1.0 were already current. Patch and minor releases only, so last_verified is unchanged. validate --strict and index clean, unit tests OK.

### C-20260926-1 · 2026-09-26 · Description rewritten to stand apart from chartwright
- because: user request; the context-health selection check scored the two descriptions at TF-IDF cosine 0.77 (near-duplicate) and flagged both as over 1,024 characters; T-20260926-1; plugin 0.8.2
- files: SKILL.md (frontmatter `description` only; body unchanged)
- The first sentence now states the job ("Maintains chartwright's knowledge base: adds, corrects, researches and audits its entries"), and the text no longer lists chart types, so chart requests stop matching it. 1,303 to 829 characters. Coverage of the old triggers: add a chart type (kept); add or update a render target (kept; examples 'add ECharts as a target' and 'add PowerPoint native charts' dropped); note or correction on an entry (kept with 'add a note to the pie chart entry' and 'never suggest gauges to me'; 'note on the line chart entry' and 'note that pies are fine for two slices' dropped as the same intent); research a chart type or question the knowledge base cannot answer (kept with the raincloud example; 'is there a chart for showing two distributions before and after' dropped as the same intent); chooser found no match and chartwright hands over (kept); re-rank popularity and velocity (kept); audit for gaps, rot and unverified entries (kept; 'which chart entries are unverified' folded into it); 'add the horizon chart to the knowledge base' and "update the chart knowledge base" covered by "add a chart type ... to the knowledge base" and "Maintains ... knowledge base"; refresh phrases kept; "Not for" clause names chartwright and graphify.

### C-20260918-3 · 2026-09-18 · Procedure C: check for an existing note before appending
- because: T-20260918-4 action-1 (the tester found the note already in HEAD and had no rule for that case)
- files: references/procedures.md (path C)
- Grep the chart file for the note's key words first; an equivalent note means "say so and stop", not a duplicate dated line.

### C-20260918-5 · 2026-09-18 · Path D2: record a platform test
- because: user request (see chartwright:C-20260918-11)
- files: references/procedures.md (D2)
- `cw.py tested` plus `cw.py index` and a changelog entry is the whole procedure; failures land in the target's Limits too.

### C-20260918-4 · 2026-09-18 · Added the cycle plot (seasonal subseries plot) to the knowledge base
- because: user request ("add a chart type called 'cycle plot' ... family change-over-time"); R-20260918-1
- files: kb/charts/cycle-plot.md (new), kb/charts/calendar-heatmap.md (Substitutes: prose mention became the `cycle-plot` slug), kb/INDEX.md and kb/index.json (regenerated)
- New entry with aliases (seasonal subseries plot, month plot), a support line for all 16 targets (matplotlib native via statsmodels month_plot; vega-lite, plotly, chartjs, echarts, pptx, xlsx, gsheets, observable-plot approx as facet plus mean rule; mermaid, gdocs, docx image; terminal, quickchart, d2, plantuml none) and a hand-written recipe per native or approx target. No `cw.py build` recipe yet. Validate: 83 charts, 16 targets, exit 0.

### C-20260918-2 · 2026-09-18 · SKILL.md slimmed to a router; procedures moved to references/procedures.md
- because: user request (small main file, detail on demand), evergreen protocol budget rule
- files: SKILL.md, references/procedures.md
- The five procedures (research, add chart, note, add target, audit) are sections A to E of the reference; SKILL.md keeps routing, the proof step and the output shape.

### C-20260918-1 · 2026-09-18 · Description: "add a note to the <chart> entry" phrasings
- because: T-20260918-2 (fresh-session run wrote the note through the CLI without invoking the skill: undertrigger)
- files: SKILL.md (description)
- Added the "add a note to the pie chart entry", "note on the line chart entry" and "anything that mentions the chart knowledge base or a chart's entry" phrasings.

### C-20260917-1 · 2026-09-17 · Created as an evergreen unit
- because: user request
- files: SKILL.md, RESEARCH.md, LEARNINGS.md, evergreen.json (skills: also TESTS.md and evals/evals.json)
- Initial version. Tier `moderate`, interval 30d. See R-20260917-1 for the research basis; the first test run, for a skill, is logged in TESTS.md.
