# 2026-12-20: --log-y and --partial-from (1.7.0)

Charting OpenAlex works per year (a local mirror, release 2026-10-14) needed a log axis (150k to 44M per year) and a way to mark 2026 as partial (snapshot cut mid-October). Added both to `cw.py build` for vega-lite, with a test. Counts: DuckDB `group by publication_year` over works parquet, 3.3 min with 12 threads.
