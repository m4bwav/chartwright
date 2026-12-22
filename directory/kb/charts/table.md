---
name: Table
slug: table
aliases: [data table, heat table, table with bars, ranked table, sortable table, crosstab, pivot table, table as visualization]
family: table
also: [magnitude, ranking]
question: What are the exact values, across several measures per row, and where are the patterns?
shapes: ["n,q+", "n,text+", "n,q,text", "text"]
goals: [table, exact values, look up, precise, several measures, many columns, list, reference, sortable, numbers, heat table, ranked list, crosstab, totals]
max_series: 0
max_categories: 50
evidence: high
popularity: rising
status: stable
support:
  mermaid: native
  vega-lite: approx
  plotly: native
  chartjs: none
  matplotlib: native
  terminal: native
  echarts: none
  pptx: approx
  quickchart: none
  xlsx: native
  gdocs: image
  docx: native
  gsheets: image
  observable-plot: none
  d2: approx
  plantuml: none
added: 2026-09-17
last_verified: 2026-09-17
sources: [https://www.datawrapper.de/blog/chart-types-guide, https://datavizcatalogue.com/methods/table.html, https://plotly.com/javascript/table/, https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.table.html, https://www.w3.org/WAI/tutorials/tables/, https://github.github.com/gfm/]
---

# Table

## When to use

- Readers need exact values: prices, targets, dates, identifiers; a chart forces estimation where a number was wanted.
- Several measures per row (name, revenue, growth, margin, headcount): no single chart holds five measures readably; a sorted table does.
- Look-up tasks: the reader arrives with a category in mind and wants its row, not the overall pattern.
- Up to about 50 rows in a document; more needs sorting, search, or pagination in an interactive table.
- Add visual encodings inside the table when a pattern also matters: inline bars for one measure, a sequential fill (heat table) for another, sparklines for trend; the table stays the primary reading.
- Values in different units (dollars, days, percent) or detail rows with their totals: a chart needs one scale per unit, a table does not (Few 2012 ch. 4).
- Excels at: precision, many measures, and accessibility (the most screen-reader-friendly format).

Layout (Few 2012 ch. 8, pp. 158-183; practitioner rules, not tested in studies):

- One measure over two categories: a crosstab, with the shorter list of short names across. It is smaller than a flat list and puts the values to compare side by side. Several measures: one column each.
- Time runs across, ranks run down. Rows follow an order the labels carry (months, sizes), else the value the message is about; A to Z only when readers look up names.
- A derived column stands right of the column it comes from. Columns to compare stand next to each other.
- White space first, a light fill for a wide row second, thin light rules under the header and above totals last. Never a grid.
- Totals where they help, visibly different from the detail; put them first when they are the message. Rates and averages have no total.
- No more decimals than the question needs, just enough that ranks stay visible. Cut large numbers to thousands or millions and say so in the header.

## When not to use

- The message is a trend, a distribution, or a relationship: readers cannot see shape in a column of numbers; draw the `line`, `histogram`, or `scatter` and offer the table as the alternative.
- One measure across many categories where the ranking is the point: a sorted `bar` reads faster.
- Rainbow or red-green heat colouring as the only cue: the pattern is lost for colour-blind readers and the numbers must remain printed.
- Unsorted rows: a table in arbitrary order is a lookup only; `cw.py build` ranks by the first number column unless the labels have an order.
- Too many columns to fit: split into two tables or drop columns nobody will read.

## Substitutes

- One measure, ranking: `bar` or `lollipop`.
- Two measures, relationship: `scatter`.
- Many rows by many measures, pattern only: `heatmap`.
- One number: `stat-tile`.
- Every chart in this knowledge base should offer a table as its accessible alternative, so the table is also the universal fallback.

## Evidence

- Reading a printed number is exact, so for the lookup task nothing beats a table; Cleveland and McGill 1984's ranking applies to estimation, not to reading text, and the accuracy of a table for exact values is not in dispute, hence `high`.
- Inline bars and heat fills add length and colour encodings on top of the numbers: bars (length on a common baseline) are accurate for scanning; colour saturation is at the bottom of the ranking and shows only pattern, so keep the numbers printed.
- Datawrapper (Muth 2025) and Few both treat tables as the right answer when precise values or many measures matter; the 2026-09-17 taxonomy research lists table-as-visualisation as rising across editorial tools.
- Franconeri et al. 2021: sorting turns a lookup table into a fast ranking; alignment of decimal points makes magnitude comparison a shape task.

## Accessibility

- A real HTML table (`<table>`, `<th scope="col">`, a `<caption>`) or a markdown table, never an image of a table; screen readers navigate by cell.
- Numbers right-aligned with one count of decimals and thousands separators; text left-aligned; units in the header, not in every cell. Codes, years and ids are text. In Markdown tables this is the usual fault: 94% of the 657 number columns in 2,997 tables from working repositories were not right-aligned, and 72% of the 1,877 in the docs of 12 public ones (measured 2026-12-22). `cw.py lint notes.md` finds them and `--fix` sets them.
- Inline bars and heat fills are decoration; the value stays printed in the cell at 4.5:1 contrast against any fill (use light fills only).
- Light striping in one direction so rows of 8 or more columns can be followed.
- Repeat the header row on every printed page: `<thead>` does it by itself in a browser, Word and Excel need the setting below.
- Sortable interactive tables need keyboard-operable headers; state the current sort in the caption.

## Build

### mermaid

A Markdown table, which every Mermaid host renders. `--target markdown` is the same.

- One column per measure: `cw.py build --chart table --target markdown --data plants.csv --x plant --y revenue,margin,headcount --title "Pune earns the most" --source "Plant ledger, 2026"`
- Crosstab of one measure: `cw.py build --chart table --target markdown --data costs.csv --x team --series year --y cost --flag total`

```markdown
| team | 2024 | 2025 | Total |
|---|---:|---:|---:|
| B | 1 | 20 | 21 |
| A | 4 | 3 | 7 |
| **Total** | **5** | **23** | **28** |
```

The builder moves a unit that every cell repeats into the header, leaves codes and years as text, prints a dash for a missing value, refuses to add rates or averages, and escapes `|` and `<` in the data. `--decimals N` sets the decimals, `--flag keepOrder` keeps the file's order, `--agg none` stops when two rows share a cell.

Check tables written by hand with `cw.py lint notes.md`: `number-left`, `mixed-decimals`, `mixed-units`, and `lost-cells`, a row whose extra cells GitHub drops without a word. The usual cause is a pipe inside backticks, which still ends the cell (GitHub Flavored Markdown 4.10): write `\|` there too. `--fix` right-aligns number columns and escapes those pipes, and changes nothing else. It is for pages GitHub renders: a Jekyll site (kramdown) needs no escape inside backticks and would show the backslash.

A block-character bar column (`████░░`) gives an inline bar in plain markdown. Hand-written.

### html

`cw.py build --chart table --target html --data plants.csv --x plant --y revenue,margin --title "..." --html --out table.html`: a real `<table>` with a caption, scoped headers, digits of equal width and light rules. Without `--html` it is a fragment to paste. Browsers print a `<tfoot>` at the foot of every page, so the builder's style takes the total row out of that group.

### vega-lite

`approx`: a table is `text` marks on a grid: `y` nominal by row, one `text` layer per column each with a fixed `"x": {"datum": ...}` position, plus a `rect` layer coloured by a value for a heat table or a thin `bar` layer for inline bars. Fine for a static heat table under 30 rows; no sorting or interaction. Hand-written; render with `cw.py render --target vega-lite --in chart.vl.json --out chart.svg`.

### plotly

`{"type": "table", "header": {"values": ["Product", "Revenue", "Growth"], "align": ["left", "right", "right"]}, "cells": {"values": [products, revenues, growths], "align": ["left", "right", "right"], "fill": {"color": [...]}}}`; `cells.fill.color` per column gives a heat table. Hand-written; open with `cw.py render --target plotly --in fig.json --out chart.html`. In a web page a plain HTML table is more accessible than the canvas-like table trace.

### matplotlib

`ax.axis("off"); tbl = ax.table(cellText=rows, colLabels=headers, loc="center", cellLoc="right"); tbl.auto_set_font_size(False); tbl.set_fontsize(9)`; colour cells with `tbl[(i, j)].set_facecolor(cmap(norm(value)))` for a heat table. Hand-written; run with `cw.py render --target matplotlib --in chart.py --out chart.png`. Prefer a real table in the host document whenever it supports one.

### terminal

`cw.py build --chart table --target terminal --data plants.csv --x plant --y revenue,margin`: aligned columns with a rule under the header.

### pptx

Approximate: a native table (`slide.shapes.add_table`), not a chart.

### docx

A Word table, never a picture of one. Hand-written with python-docx: `t = doc.add_table(rows=0, cols=n)`; for each row fill `t.add_row().cells`; set `cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT` in number columns; `t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))` repeats the header row on every page.

### xlsx

The cells are the table. Hand-written with openpyxl: write numbers as numbers, one `number_format` per column (`#,##0.0`), `Alignment(horizontal="right")` on number headers, `ws.freeze_panes = "B2"`, `ws.print_title_rows = "1:1"` for a header on every printed page, `ws.sheet_view.showGridLines = False`.

### d2

a `sql_table` shape (one row per field) or a `grid-columns: N` container of cells; D2 draws structure, not sortable data. Hand-written.

## Notes

- 2026-12-22: builder, lint and layout rules added after Few 2012 ch. 8. `docx` and `xlsx` said `image`, against this page's own rule; both recipes were printed from LibreOffice (80 rows, header on every page), not opened in Word or Excel.
- 2026-09-17: written from the 2026-09-17 taxonomy research. Chart.js draws no tables (`none`); use HTML.
