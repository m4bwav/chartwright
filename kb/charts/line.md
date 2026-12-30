---
name: Line chart
slug: line
aliases: [line graph, time series chart, trend line, multi-line chart, spaghetti chart]
family: change-over-time
also: [correlation, magnitude]
question: How does a value change over time, and how do a few series compare as they change?
shapes: ["time,q", "time,q*n", "o,q", "o,q*n"]
goals: [trend, over time, change, growth, decline, forecast, history, series, price, rate, daily, monthly, yearly]
max_series: 5
max_categories: 0
evidence: high
popularity: core
status: stable
support:
  mermaid: native
  vega-lite: native
  plotly: native
  chartjs: native
  matplotlib: native
  terminal: native
  echarts: native
  pptx: native
  quickchart: native
  xlsx: native
  gdocs: image
  docx: image
  gsheets: native
  observable-plot: native
  d2: none
  plantuml: native
added: 2026-09-17
last_verified: 2026-09-17
sources: [https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary, https://www.datawrapper.de/blog/chart-types-guide, https://journals.sagepub.com/doi/10.1177/15291006211051956]
---

# Line chart

## When to use

- A continuous measure sampled over ordered time (or another ordered axis): prices, temperatures, traffic, rates.
- The point is the shape of change: trend, seasonality, inflection, crossing of two series.
- Up to about five series that the reader must compare at the same moments; for more, grey them and highlight one (`cw.py build --focus NAME`), or use small multiples.
- Many points (hundreds or thousands): a line stays legible where bars turn into a wall.
- Excels at: showing slope and shape at a glance; the eye reads slope and crossing points quickly (Franconeri et al. 2021).

## When not to use

- Categories with no order (products, countries): a line implies continuity that does not exist; use a bar or dot plot.
- Very few periods (2 to 4) and the message is the totals, not the shape: a column chart or a slope chart.
- Discrete counts per period where the total matters (units sold per quarter): columns say "amount" better than a line.
- More than about five series with similar values: the spaghetti hides everything; facet.
- Two measures on different scales on one chart (dual axis) when the question is about their crossing or correlation: the crossing point is an artefact of axis choice; use two panels or index both to 100. A dual axis with colour-keyed axes is acceptable when absolute levels matter (Muth 2026).
- Irregular sampling with big gaps: connect-the-dots invents values; show points, or a step chart when the value holds until the next change.
- A period without a record inside a regular series: break the line there and say why; never join over it (Schwabish 2021 ch. 5). `cw.py build` leaves the place empty and names it; where nothing happened, the row needs a 0.
- The message is the difference between two series: draw the difference. The eye takes the nearest distance between two curves for the gap (Schwabish 2021 ch. 5).

## Substitutes

- Few periods, discrete totals: `column` (bar over time).
- Two periods, many entities: `slope`.
- Rank changes over time: `bump`.
- Many series: `small-multiples` of lines; or `heatmap` with time on x and series on y.
- Value holds between changes (prices, status): `step`.
- Volume plus trend for one series: `area`; several stacked parts of a total over time: `stacked-area` (only when the total matters).
- Distribution over time: `ridgeline` or box plots per period; uncertainty: `range-band` (fan chart).
- Daily values over years: `calendar-heatmap`.

## Evidence

- Position on a common scale is the most accurately read encoding (Cleveland and McGill 1984; Heer and Bostock 2010): a line is position over time, hence `high`.
- Slope and shape are read as fast global features, while comparing two distant points is slow (Franconeri et al. 2021), so annotate the specific comparison the reader must make.
- Aspect ratio: bank typical slopes to about 45 degrees (Cleveland 1993); a very wide chart flattens real change.
- The y axis need not start at zero for a line, but say so when it does not; a truncated axis exaggerates change. When values go below zero, make the zero line heavier than the grid (Schwabish 2021 ch. 5, a book rule, unverified here).

## Accessibility

- Direct-label series at their right ends instead of a legend when 5 or fewer; a legend is still present for 2 or more series (identity must not be colour-alone).
- Distinguish series by colour and by line style or marker when more than three, for colour-blind readers and greyscale print.
- Provide a text alternative: "Line chart of <measure> from <start> to <end>; it rose from A to B, with a dip in <period>." Offer the table on request.
- Contrast: 3:1 for the line against the background; 2 px minimum stroke.

## Build

### mermaid

```mermaid
xychart-beta
    title "Price over time"
    x-axis [Jan, Feb, Mar, Apr, May, Jun]
    y-axis "USD"
    line [100, 104, 101, 110, 115, 112]
```

`cw.py build --chart line --target mermaid --data prices.csv --x date --y price`. Several series are several `line "2026" [...]` rows; the names draw a legend on Mermaid 11.17 or later, so for older hosts say in a caption which line is which. A missing value cannot be left out: Mermaid draws no gap. x values are category labels, so dates render as given: pre-format them (`2026-01` or `Jan`).

### vega-lite

```json
{"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "data": {"url": "prices.csv"},
 "mark": {"type": "line", "point": true},
 "encoding": {"x": {"field": "date", "type": "temporal"}, "y": {"field": "price", "type": "quantitative"},
              "color": {"field": "series", "type": "nominal"}}}
```

`cw.py build --chart line --target vega-lite --data prices.csv --x date --y price [--series col] [--html]`. Use `"type": "temporal"` for dates so the axis formats them; drop `point` above about 40 points; `"y": {"scale": {"zero": false}}` when the range is far from zero. End labels: add a `text` layer filtered to the last date.

### plotly

`{"type": "scatter", "mode": "lines+markers", "name": "2026", "x": [...], "y": [...]}` per series; `layout.hovermode = "x unified"` gives one tooltip per date. `cw.py build --chart line --target plotly ... --html`.

### chartjs

`{"type": "line", "data": {"labels": [...], "datasets": [{"label": "2026", "data": [...]}]}}`; for real time axes add `chartjs-adapter-date-fns` and `scales.x.type = "time"`. `cw.py build --chart line --target chartjs ... --html`.

### matplotlib

`ax.plot(dates, values, marker="o", linewidth=2, label=name)` per series, `ax.legend()` or end labels via `ax.annotate`, dates through `matplotlib.dates.DateFormatter`. `cw.py build --chart line --target matplotlib --data prices.csv --x date --y price --out chart.py --png chart.png` then `cw.py render --target matplotlib --in chart.py --out chart.png`.

### terminal

`cw.py build --chart line --target terminal --data prices.csv --x date --y price` prints a block sparkline with endpoints and range; one line per series with `--series`.

### echarts

`cw.py build --chart line --target echarts --data file.csv --x <x> --y <y> [--series <s>] --html` writes the option and page.

### pptx

`cw.py build --chart line --target pptx --data file.csv --x <x> --y <y> [--series <s>] --out chart.py --png chart.pptx` then `cw.py render --target pptx --in chart.py --out chart.pptx` (editable native chart).

### quickchart

`cw.py build --chart line --target quickchart --data file.csv --x <x> --y <y> [--series <s>]` prints a markdown image line whose URL renders the chart (data is public in the URL).

### xlsx

`cw.py build --chart line --target xlsx --data file.csv --x <x> --y <y> [--series <s>] --out chart.py --png chart.xlsx` then `cw.py render --target xlsx --in chart.py --out chart.xlsx` (data sheet plus editable chart).

### plantuml

`cw.py build --chart line --target plantuml --data file.csv --x <x> --y <y> [--series <s>]` writes an `@startchart` block (PlantUML 1.2026.0+); render with `plantuml -tsvg` or the Kroki URL `cw.py render` prints.

### observable-plot

`cw.py build --chart line --target observable-plot --data file.csv --x <x> --y <y> [--series <s>]` emits the `Plot.plot({...})` snippet; add `--html --out page.html` for a page (d3 and Plot 0.6 from jsdelivr).

### gsheets

`cw.py build --chart line --target gsheets --data file.csv --x <x> --y <y> [--series <s>] --out chart.json` writes `values` for `spreadsheets.values.update` at A1 and an `addChart` request for `spreadsheets.batchUpdate` (sheetId 0).

## Notes

- 2026-09-17: written from the 2026-09-17 taxonomy research; the canonical example for the knowledge base format.
- 2026-09-18: prefer end labels over a legend when there are three series or fewer
