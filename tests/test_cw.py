"""Tests for scripts/cw.py. Standard library only: `python -m unittest discover -s tests -v`.

Rendering tests skip when the renderer (vl_convert, matplotlib, mmdc/npx) is absent, so the
suite passes on a bare machine and proves more where the tools exist.
"""
import argparse, datetime, io, json, math, os, re, shutil, subprocess, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cw  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cw.main(["--strict", *argv])
    return rc, buf.getvalue()


class FrontmatterTests(unittest.TestCase):
    def test_parse_scalars_lists_maps(self):
        fm, body = cw.parse_frontmatter('---\nname: X\nn: 3\nf: 1.5\nb: true\nl: [a, "b, c", 2]\nm:\n  k: native\n  j: none\nq: "quoted: colon"\n---\nbody\n')
        self.assertEqual(fm["name"], "X")
        self.assertEqual(fm["n"], 3)
        self.assertEqual(fm["f"], 1.5)
        self.assertIs(fm["b"], True)
        self.assertEqual(fm["l"], ["a", "b, c", 2])
        self.assertEqual(fm["m"], {"k": "native", "j": "none"})
        self.assertEqual(fm["q"], "quoted: colon")
        self.assertEqual(body.strip(), "body")

    def test_sections_and_subsections(self):
        secs = cw.split_sections("# T\n\n## When to use\n\n- a\n\n## Build\n\n### mermaid\n\nx\n\n### plotly\n\ny\n")
        self.assertEqual(secs["When to use"], "- a")
        sub = cw.subsections(secs["Build"])
        self.assertEqual(sub, {"mermaid": "x", "plotly": "y"})


class KnowledgeBaseTests(unittest.TestCase):
    def test_validate_passes(self):
        rc, out = run("validate")
        self.assertEqual(rc, 0, out)

    def test_every_chart_has_all_targets_and_build_recipes(self):
        charts, targets = cw.charts(), cw.targets()
        self.assertGreaterEqual(len(targets), 5)
        for slug, c in charts.items():
            sup = c["support"]
            self.assertEqual(set(sup), set(targets), f"{slug}: support map != targets")
            build = cw.subsections(cw.split_sections(c["_body"]).get("Build", ""))
            for t, lvl in sup.items():
                if lvl in ("native", "approx"):
                    self.assertIn(t, build, f"{slug}: no build recipe for {t}")

    def test_index_generates_compact_table(self):
        with tempfile.TemporaryDirectory() as tmp:  # a run writes today's date: not into the repository
            kb = Path(shutil.copytree(cw.KB, Path(tmp) / "kb"))
            with mock.patch.object(cw, "KB", kb):
                rc, out = run("index")
            self.assertEqual(rc, 0, out)
            for name in ("index.json", "INDEX.md"):
                new, ours = (re.sub(r"\d{4}-\d\d-\d\d", "", (d / name).read_text(encoding="utf-8"), count=1) for d in (kb, cw.KB))
                self.assertTrue(new == ours, f"kb/{name} is behind; run python scripts/cw.py index")
            idx = json.loads((kb / "index.json").read_text(encoding="utf-8"))
            text = (kb / "INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(len(idx["charts"]), len(cw.charts()))
        self.assertIn("| [line](charts/line.md) |", text)  # slugs link their files so the kb reads as a graph
        self.assertIn("[mermaid](targets/mermaid.md)", text)
        self.assertIn("(rules/selection.md)", text)
        # the index must stay far cheaper than the folder it summarises
        full = sum(len(p.read_text(encoding="utf-8")) for p in cw.CHARTS.glob("*.md"))
        self.assertLess(len(text) * 4, full, "INDEX.md is not compact enough")

    def test_line_exemplar_shape(self):
        c = cw.charts()["line"]
        self.assertEqual(c["family"], "change-over-time")
        self.assertIn("time,q", c["shapes"])
        self.assertEqual(c["support"]["mermaid"], "native")


class PickTests(unittest.TestCase):
    def pick(self, q, **kw):
        argv = ["--json", "pick", "--question", q]
        for k, v in kw.items():
            argv += [f"--{k}", str(v)]
        buf = io.StringIO()
        with redirect_stdout(buf):
            cw.main(argv)
        return json.loads(buf.getvalue())

    def test_named_line_chart_wins(self):
        r = self.pick("make a line graph with time as x and price as y", shape="time,q")
        self.assertEqual(r["picks"][0]["slug"], "line")

    def test_shape_mismatch_penalised(self):
        r = self.pick("compare sales by region", shape="n,q")
        self.assertTrue(all(p["slug"] != "line" or p["score"] < 6 for p in r["picks"][:1]))

    def test_target_none_warns(self):
        charts = cw.charts()
        none_slugs = [s for s, c in charts.items() if c["support"].get("mermaid") == "none"]
        if not none_slugs:
            self.skipTest("no chart lacks mermaid support yet")
        slug = none_slugs[0]
        r = self.pick(charts[slug]["name"], target="mermaid")
        hit = next((p for p in r["picks"] if p["slug"] == slug), None)
        if hit:
            self.assertTrue(any("not drawable" in w for w in hit["warnings"]))

    def test_series_cap_warning(self):
        r = self.pick("line chart of price over time", shape="time,q*n", series=12)
        line = next(p for p in r["picks"] if p["slug"] == "line")
        self.assertTrue(any("series" in w for w in line["warnings"]))

    def test_funnel_question_and_no_plural_name_trap(self):
        r = self.pick("how should I show the drop-off between signup steps")
        self.assertEqual(r["picks"][0]["slug"], "funnel")
        self.assertNotIn("step", [p["slug"] for p in r["picks"]])

    def test_survey_picks_diverging_stacked_bar(self):
        r = self.pick("survey answers agree disagree by question")
        self.assertEqual(r["picks"][0]["slug"], "diverging-stacked-bar")


class DataTests(unittest.TestCase):
    def test_profile_kinds(self):
        rc, out = run("data", str(FIX / "prices.csv"))
        prof = json.loads(out)
        self.assertEqual(prof["shape_guess"], "time,q")
        self.assertEqual(prof["rows"], 6)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, *argv):
        rc, out = run("build", *argv)
        self.assertEqual(rc, 0, out)
        return out

    def test_mermaid_line(self):
        out = self.build("--chart", "line", "--target", "mermaid", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertIn("xychart-beta", out)
        self.assertIn("line [100, 104, 101, 110, 115, 112]", out)

    def test_duplicate_x_values_are_summed(self):
        out = self.build("--chart", "bar", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertIn("bar [200, 225, 130]", out)
        out = self.build("--chart", "bar", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--agg", "mean")
        self.assertIn("bar [100, 112.5, 65]", out)

    def test_composed_vega_lite_recipes(self):
        out = self.build("--chart", "waterfall", "--target", "vega-lite", "--data", str(FIX / "waterfall.csv"), "--x", "step", "--y", "change")
        spec = json.loads(out)
        self.assertEqual(spec["transform"][0]["window"][0]["op"], "sum")
        self.assertEqual(spec["encoding"]["y2"], {"field": "end"})
        out = self.build("--chart", "slope", "--target", "vega-lite", "--data", str(FIX / "slope.csv"), "--x", "period", "--y", "value", "--series", "city")
        spec = json.loads(out)
        self.assertEqual(len(spec["layer"]), 2)
        self.assertEqual(spec["layer"][1]["transform"][0]["filter"], {"field": "period", "equal": "2026"})
        out = self.build("--chart", "small-multiples", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertEqual(json.loads(out)["facet"]["field"], "product")
        out = self.build("--chart", "stacked-bar-100", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertEqual(json.loads(out)["encoding"]["y"]["stack"], "normalize")
        rc, out = run("build", "--chart", "dumbbell", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(rc, 1)
        self.assertIn("needs --series", out)

    def test_mermaid_named_series_flag(self):
        out = self.build("--chart", "line", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product", "--flag", "namedSeries")
        self.assertIn("xychart\n", out)
        self.assertIn('line "A" [120, 95, 60]', out)
        self.assertNotIn("%% series", out)

    def test_terminal_sparkline_and_bars(self):
        out = self.build("--chart", "line", "--target", "terminal", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertIn("100 -> 112", out)
        self.assertEqual(len([c for c in out.splitlines()[1].split()[0] if c in cw.BLOCKS]), 6)
        out = self.build("--chart", "bar", "--target", "terminal", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertIn("South", out)
        self.assertIn("225", out)

    def test_echarts_option_shapes(self):
        out = self.build("--chart", "stacked-bar", "--target", "echarts", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        opt = json.loads(out)
        self.assertEqual(opt["xAxis"]["data"], ["North", "South", "East"])
        self.assertEqual([s["stack"] for s in opt["series"]], ["total", "total"])
        out = self.build("--chart", "sankey", "--target", "echarts", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertEqual(json.loads(out)["series"][0]["links"][0], {"source": "North", "target": "A", "value": 120.0})
        html = self.tmp / "e.html"
        self.build("--chart", "pie", "--target", "echarts", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--html", "--out", str(html))
        self.assertIn("echarts.init", html.read_text(encoding="utf-8"))

    def test_pptx_script_compiles_and_quickchart_url(self):
        out = self.build("--chart", "column", "--target", "pptx", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product", "--png", str(self.tmp / "c.pptx"))
        compile(out, "c.py", "exec")
        self.assertIn("XL_CHART_TYPE.COLUMN_CLUSTERED", out)
        out = self.build("--chart", "line", "--target", "quickchart", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertTrue(out.startswith("![price by date](https://quickchart.io/chart?version=4"))
        self.assertIn("%22type%22%3A%22line%22", out)

    def test_xlsx_script_and_render(self):
        out = self.build("--chart", "stacked-bar", "--target", "xlsx", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product", "--png", str(self.tmp / "c.xlsx"))
        compile(out, "c.py", "exec")
        self.assertIn("chart.grouping = 'stacked'", out)
        try:
            import openpyxl  # noqa: F401
        except ImportError:
            self.skipTest("openpyxl not installed")
        script, book = self.tmp / "c.py", self.tmp / "c.xlsx"
        script.write_text(out, encoding="utf-8")
        rc, msg = run("render", "--target", "xlsx", "--in", str(script), "--out", str(book))
        self.assertEqual(rc, 0, msg)
        self.assertGreater(book.stat().st_size, 5000)

    def test_mermaid_pie_and_sankey(self):
        out = self.build("--chart", "pie", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        for part in ('"North" : 200', '"South" : 225', '"East" : 130'):  # two rows each: Mermaid keeps the first of two slices with one name
            self.assertIn(part, out)
        out = self.build("--chart", "sankey", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertIn("sankey-beta", out)
        self.assertIn("North,A,120", out)

    def test_vega_lite_types_and_series(self):
        out = self.build("--chart", "grouped-bar", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        spec = json.loads(out)
        self.assertEqual(spec["mark"], "bar")
        self.assertEqual(spec["encoding"]["x"]["type"], "nominal")
        self.assertEqual(spec["encoding"]["xOffset"]["field"], "product")
        self.assertEqual(spec["data"]["values"][0]["sales"], 120.0)
        out = self.build("--chart", "line", "--target", "vega-lite", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertEqual(json.loads(out)["encoding"]["x"]["type"], "temporal")

    def test_vega_lite_accepts_dot_plot_slug(self):
        # the kb slug is dot-plot; the builder used to know it only as "dot"
        rc, out = run("build", "--chart", "dot-plot", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(rc, 0)
        spec = json.loads(out)
        self.assertEqual(spec["mark"], "point")
        rc, short = run("build", "--chart", "dot", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(json.loads(short), spec)

    def test_vega_lite_data_by_url(self):
        out = self.build("--chart", "line", "--target", "vega-lite", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price", "--flag", "dataByUrl")
        self.assertEqual(json.loads(out)["data"], {"url": "prices.csv"})

    def test_plotly_and_chartjs_and_html(self):
        out = self.build("--chart", "stacked-bar", "--target", "plotly", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        fig = json.loads(out)
        self.assertEqual(fig["layout"]["barmode"], "stack")
        self.assertEqual(len(fig["data"]), 2)
        html = self.tmp / "c.html"
        self.build("--chart", "line", "--target", "chartjs", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price", "--html", "--out", str(html))
        text = html.read_text(encoding="utf-8")
        self.assertIn("new Chart(", text)
        self.assertIn('"type": "line"', text)
        page = self.tmp / "p.html"
        self.build("--chart", "bar", "--target", "plotly", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--html", "--out", str(page))
        major, minor = re.search(r"plotly-([0-9]+)[.]([0-9]+)[.][0-9]+[.]min[.]js", page.read_text(encoding="utf-8")).groups()
        self.assertGreaterEqual((int(major), int(minor)), (4, 3))  # 4.2 and 4.3 carry security fixes

    def test_matplotlib_script_is_valid_python(self):
        out = self.build("--chart", "bar", "--target", "matplotlib", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--png", str(self.tmp / "x.png"))
        compile(out, "chart.py", "exec")
        self.assertIn("ax.bar(", out)

    def test_unknown_column_fails_strict(self):
        rc, out = run("build", "--chart", "line", "--target", "mermaid", "--data", str(FIX / "prices.csv"), "--x", "nope", "--y", "price")
        self.assertEqual(rc, 1)
        self.assertIn("not in", out)

    def test_unknown_recipe_fails_soft_without_strict(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cw.main(["build", "--chart", "chord", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales"])
        self.assertEqual(rc, 0)
        self.assertIn("no recipe", buf.getvalue())


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_vega_lite_png_and_svg(self):
        try:
            import vl_convert  # noqa: F401
        except ImportError:
            self.skipTest("vl_convert not installed")
        spec = self.tmp / "s.vl.json"
        run("build", "--chart", "line", "--target", "vega-lite", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price", "--out", str(spec))
        for ext in ("png", "svg"):
            out = self.tmp / f"c.{ext}"
            rc, msg = run("render", "--target", "vega-lite", "--in", str(spec), "--out", str(out))
            self.assertEqual(rc, 0, msg)
            self.assertGreater(out.stat().st_size, 1000)

    def test_matplotlib_png(self):
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest("matplotlib not installed")
        script, png = self.tmp / "c.py", self.tmp / "c.png"
        run("build", "--chart", "line", "--target", "matplotlib", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price", "--out", str(script), "--png", str(png))
        rc, msg = run("render", "--target", "matplotlib", "--in", str(script), "--out", str(png))
        self.assertEqual(rc, 0, msg)
        self.assertGreater(png.stat().st_size, 1000)

    def test_pptx_render_writes_file(self):
        try:
            import pptx  # noqa: F401
        except ImportError:
            self.skipTest("python-pptx not installed")
        script, deck = self.tmp / "c.py", self.tmp / "c.pptx"
        run("build", "--chart", "bar", "--target", "pptx", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--out", str(script), "--png", str(deck))
        rc, msg = run("render", "--target", "pptx", "--in", str(script), "--out", str(deck))
        self.assertEqual(rc, 0, msg)
        self.assertGreater(deck.stat().st_size, 10000)


class AuthoringTests(unittest.TestCase):
    def test_new_chart_and_note_roundtrip(self):
        slug = "zz-test-chart"
        p = cw.CHARTS / f"{slug}.md"
        try:
            rc, out = run("new-chart", slug, "--name", "Test chart", "--family", "magnitude", "--shapes", "n,q")
            self.assertEqual(rc, 0, out)
            self.assertTrue(p.exists())
            rc, out = run("validate")
            self.assertEqual(rc, 1)  # the stub has TODOs; validate must catch them
            self.assertIn(f"{slug}.md: contains TODO", out)
            rc, out = run("note", slug, "pies are fine for two slices")
            self.assertEqual(rc, 0, out)
            self.assertIn("pies are fine for two slices", p.read_text(encoding="utf-8"))
        finally:
            if p.exists():
                p.unlink()

    def test_cli_launchers_exist(self):
        self.assertTrue((ROOT / "scripts" / "cw.ps1").exists())
        self.assertTrue((ROOT / "scripts" / "cw.sh").exists())
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "cw.py"), "targets"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("mermaid", r.stdout)



class NewTargetTests(unittest.TestCase):
    """plantuml, d2, observable-plot, gsheets, docx (0.5.0) and the fixes from the fresh-session runs."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, *argv):
        rc, out = run("build", *argv)
        self.assertEqual(rc, 0, out)
        return out

    def test_plantuml_chart_block(self):
        out = self.build("--chart", "bar", "--target", "plantuml", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertTrue(out.startswith("@startchart" + chr(10)))
        self.assertIn('v-axis "sales" 0 --> 150', out)
        self.assertIn('bar "A" [120, 95, 60]', out)
        self.assertIn("legend right", out)
        out = self.build("--chart", "stacked-bar", "--target", "plantuml", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertIn("stackMode stacked", out)
        rc, out = run("build", "--chart", "pie", "--target", "plantuml", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(rc, 1)

    def test_d2_network_and_refusal(self):
        out = self.build("--chart", "network", "--target", "d2", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertIn("North -> A: 120", out)
        self.assertIn("direction: right", out)
        rc, out = run("build", "--chart", "bar", "--target", "d2", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(rc, 1)
        self.assertIn("diagrams, not data charts", out)

    def test_observable_plot_snippet_and_page(self):
        out = self.build("--chart", "line", "--target", "observable-plot", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertIn('new Date("2026-01-01")', out)
        self.assertIn('Plot.lineY(data, {x: "x", y: "y", marker: true})', out)
        out = self.build("--chart", "grouped-bar", "--target", "observable-plot", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        self.assertIn('fx: "x"', out)
        self.assertIn("color: {legend: true}", out)
        html = self.tmp / "p.html"
        self.build("--chart", "column", "--target", "observable-plot", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--html", "--out", str(html))
        text = html.read_text(encoding="utf-8")
        self.assertIn("@observablehq/plot@0.6", text)
        self.assertIn("append(chart)", text)

    def test_gsheets_values_and_add_chart(self):
        out = self.build("--chart", "stacked-bar", "--target", "gsheets", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        d = json.loads(out)
        self.assertEqual(d["values"][0], ["region", "A", "B"])
        spec = d["requests"][0]["addChart"]["chart"]["spec"]["basicChart"]
        self.assertEqual((spec["chartType"], spec["stackedType"], len(spec["series"])), ("COLUMN", "STACKED", 2))
        self.assertEqual(spec["domains"][0]["domain"]["sourceRange"]["sources"][0]["endRowIndex"], 4)
        out = self.build("--chart", "donut", "--target", "gsheets", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(json.loads(out)["requests"][0]["addChart"]["chart"]["spec"]["pieChart"]["pieHole"], 0.5)

    def test_docx_script_and_render(self):
        script, doc = self.tmp / "c.py", self.tmp / "report.docx"
        out = self.build("--chart", "bar", "--target", "docx", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--out", str(script), "--png", str(doc))
        text = script.read_text(encoding="utf-8")
        compile(text, "c.py", "exec")
        self.assertIn("doc.add_picture", text)
        try:
            import docx, vl_convert  # noqa: F401
        except ImportError:
            self.skipTest("python-docx or vl_convert not installed")
        rc, msg = run("render", "--target", "docx", "--in", str(script), "--out", str(doc))
        self.assertEqual(rc, 0, msg)
        import zipfile
        self.assertTrue(any(n.startswith("word/media/") for n in zipfile.ZipFile(doc).namelist()))

    def test_y2_compositions(self):
        out = self.build("--chart", "bullet", "--target", "vega-lite", "--data", str(FIX / "bullet.csv"), "--x", "kpi", "--y", "actual", "--y2", "target", "--series", "poor")
        d = json.loads(out)
        self.assertEqual(len(d["layer"]), 3)
        self.assertEqual(d["layer"][2]["encoding"]["x"]["field"], "target")
        out = self.build("--chart", "range-band", "--target", "vega-lite", "--data", str(FIX / "band.csv"), "--x", "date", "--y", "low", "--y2", "high", "--series", "mean")
        d = json.loads(out)
        self.assertEqual(d["layer"][0]["encoding"]["y2"]["field"], "high")
        self.assertEqual(d["encoding"]["x"]["axis"]["tickCount"], "month")
        out = self.build("--chart", "connected-scatter", "--target", "vega-lite", "--data", str(FIX / "connected.csv"), "--x", "unemployment", "--y", "inflation", "--series", "year")
        self.assertEqual(json.loads(out)["encoding"]["order"]["field"], "year")
        out = self.build("--chart", "bump", "--target", "vega-lite", "--data", str(FIX / "bump.csv"), "--x", "period", "--y", "rank", "--series", "team")
        self.assertEqual(json.loads(out)["encoding"]["y"]["scale"]["domain"], [0.5, 3.5])
        rc, out = run("build", "--chart", "bullet", "--target", "vega-lite", "--data", str(FIX / "bullet.csv"), "--x", "kpi", "--y", "actual")
        self.assertEqual(rc, 1)
        rc, out = run("build", "--chart", "bullet", "--target", "vega-lite", "--data", str(FIX / "bullet.csv"), "--x", "kpi", "--y", "actual", "--y2", "nope")
        self.assertEqual(rc, 1)
        out = self.build("--chart", "range-band", "--target", "observable-plot", "--data", str(FIX / "band.csv"), "--x", "date", "--y", "low", "--y2", "high")
        self.assertIn('y2: "y2"', out)
        self.assertIn('"y2": 110.0', out)

    def test_real_questions_regression(self):
        cases = [("how did monthly active users change over the last two years", "time,q", "line"),
                 ("distribution of response times across servers", "n,q*n", "boxplot"),
                 ("which steps of the checkout lose the most users", "o,q", "funnel"),
                 ("compare 2025 and 2026 revenue for each region", "n,n,q", "grouped-bar"),
                 ("correlation between ad spend and signups", "q,q", "scatter"),
                 ("survey answers from strongly disagree to strongly agree per question", "n,o,q", "diverging-stacked-bar"),
                 ("flow of visitors from source to landing page to conversion", "n,n,q", "sankey")]
        for q, shape, want in cases:
            buf = io.StringIO()
            with redirect_stdout(buf):
                cw.main(["--json", "pick", "--question", q, "--shape", shape])
            self.assertEqual(json.loads(buf.getvalue())["picks"][0]["slug"], want, q)

    def test_plotly_and_matplotlib_compositions(self):
        d = json.loads(self.build("--chart", "waterfall", "--target", "plotly", "--data", str(FIX / "waterfall.csv"), "--x", "step", "--y", "change"))
        self.assertEqual(d["data"][0]["type"], "waterfall")
        d = json.loads(self.build("--chart", "dumbbell", "--target", "plotly", "--data", str(FIX / "dumbbell.csv"), "--x", "city", "--y", "before", "--y2", "after"))
        self.assertEqual(len(d["data"]), 5)
        self.assertEqual(d["data"][-1]["name"], "after")
        d = json.loads(self.build("--chart", "bullet", "--target", "plotly", "--data", str(FIX / "bullet.csv"), "--x", "kpi", "--y", "actual", "--y2", "target"))
        self.assertEqual(d["layout"]["barmode"], "overlay")
        for chart, args in (("waterfall", ["--data", str(FIX / "waterfall.csv"), "--x", "step", "--y", "change"]),
                            ("dumbbell", ["--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product"]),
                            ("bullet", ["--data", str(FIX / "bullet.csv"), "--x", "kpi", "--y", "actual", "--y2", "target", "--series", "poor"])):
            out = self.build("--chart", chart, "--target", "matplotlib", *args, "--png", str(self.tmp / (chart + ".png")))
            compile(out, chart + ".py", "exec")
            self.assertIn("fig.savefig", out)
        d = json.loads(self.build("--chart", "dumbbell", "--target", "vega-lite", "--data", str(FIX / "dumbbell.csv"), "--x", "city", "--y", "before", "--y2", "after"))
        self.assertEqual(d["transform"][0]["fold"], ["before", "after"])
        rc, out = run("build", "--chart", "dumbbell", "--target", "plotly", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(rc, 1)

    def test_tested_command_roundtrip(self):
        target = ROOT / "kb" / "targets" / "plantuml.md"
        original = target.read_bytes()
        untested, n = re.subn(r"^tested:.*?^(?=sources:)", "tested: untested" + chr(10), target.read_text(encoding="utf-8"), flags=re.M | re.S)
        self.assertEqual(n, 1)
        try:
            target.write_text(untested, encoding="utf-8")
            rc, out = run("tested", "plantuml", "--platform", "macOS", "rendered chart.svg with plantuml 1.2026.1 and opened it")
            self.assertEqual(rc, 0, out)
            text = target.read_text(encoding="utf-8")
            self.assertRegex(text, "tested:" + chr(10) + r"  - macOS \d{4}-\d{2}-\d{2}: rendered chart.svg")
            self.assertIn("tested on macOS", text)
            self.assertIsInstance(cw.targets()["plantuml"]["tested"], list)
        finally:
            target.write_bytes(original)

    def test_global_flags_after_subcommand(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cw.main(["pick", "--question", "bar chart of sales by region", "--shape", "n,q", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["picks"][0]["slug"], "bar")

    def test_magnitude_question_picks_bar_not_beeswarm(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            cw.main(["--json", "pick", "--question", "how long does one clip take to render at each quality preset", "--shape", "n,q", "--categories", "3"])
        self.assertEqual(json.loads(buf.getvalue())["picks"][0]["slug"], "bar")

    def test_mermaid_bars_start_at_zero_and_vega_bar_sorted(self):
        out = self.build("--chart", "bar", "--target", "mermaid", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertIn('y-axis "sales" 0 --> 250', out)
        out = self.build("--chart", "line", "--target", "mermaid", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertNotIn("-->", out)
        out = self.build("--chart", "bar", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales")
        self.assertEqual(json.loads(out)["encoding"]["x"]["sort"], "-y")
        out = self.build("--chart", "line", "--target", "vega-lite", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price")
        self.assertEqual(json.loads(out)["encoding"]["x"]["axis"], {"tickCount": "month", "format": "%b %Y"})


class LintTests(unittest.TestCase):
    def codes(self, spec):
        return {f["code"] for f in cw.lint_vega_lite(spec)}

    SRC = {"text": "t", "subtitle": "Source: test"}  # since 1.4.0 a clean spec carries its source and sorts its bars
    GOOD = {"mark": "bar", "title": SRC, "data": {"values": [{"r": c, "v": v} for c, v in zip("abcdefghijklmnopqrstuvwxy", range(10, 35))]},
            "encoding": {"x": {"field": "r", "type": "nominal", "sort": "-y"}, "y": {"field": "v", "type": "quantitative"}}}

    def test_good_spec_is_quiet(self):
        self.assertEqual(self.codes(self.GOOD), set())

    def test_lie_factor_fails_on_truncated_bar(self):
        spec = json.loads(json.dumps(self.GOOD))
        spec["encoding"]["y"]["scale"] = {"domain": [9, 40]}
        f = [x for x in cw.lint_vega_lite(spec) if x["code"] == "lie-factor"]
        self.assertEqual(f[0]["level"], "fail")

    def test_uneven_time_and_tall(self):
        spec = {"mark": "line", "width": 200, "height": 400,
                "data": {"values": [{"d": d, "v": i} for i, d in enumerate(["2000", "2005", "2006", "2007", "2020"])]},
                "encoding": {"x": {"field": "d", "type": "ordinal"}, "y": {"field": "v", "type": "quantitative"}}}
        self.assertIn("uneven-time", self.codes(spec))
        spec["encoding"]["x"]["type"] = "temporal"
        c = self.codes(spec)
        self.assertNotIn("uneven-time", c)
        self.assertIn("tall-timeseries", c)

    def test_colour_checks(self):
        spec = json.loads(json.dumps(self.GOOD))
        spec["encoding"]["color"] = {"field": "v", "type": "quantitative", "scale": {"scheme": "category10"}}
        self.assertIn("hue-for-order", self.codes(spec))
        spec["encoding"]["color"] = {"field": "g", "type": "nominal", "scale": {"range": ["#d62728", "#2ca02c"]}}
        self.assertIn("red-green-pair", self.codes(spec))
        spec["encoding"]["color"]["scale"]["range"] = ["#1f77b4", "#ff7f0e"]
        self.assertEqual(self.codes(spec), set())
        spec["encoding"]["color"]["scale"]["range"] = ["#1f77b4", "#d62728"]  # L* about 47 vs 48
        self.assertIn("grey-collapse", self.codes(spec))
        spec["encoding"]["opacity"] = {"field": "r", "type": "nominal"}
        self.assertIn("integral-channels", self.codes(spec))

    def pairs(self, n=5, color=None, **more):
        """The red-green-pair messages for a stacked bar of n products."""
        rows = [{"r": "a", "g": f"g{i}", "v": 1} for i in range(n)]
        spec = {"data": {"values": rows}, "mark": "bar", "encoding": {"x": {"field": "r", "type": "nominal"}, "y": {"field": "v", "type": "quantitative"},
                "color": {"field": "g", "type": "nominal", **(color or {})}}}
        spec["encoding"].update(more.pop("encoding", {}))
        spec.update(more)
        return [f["message"] for f in cw.lint_vega_lite(spec) if f["code"] == "red-green-pair"]

    def test_red_green_pair_looks_at_every_pair(self):
        # blue, orange, green, red: the pair that merges is not the first two
        got = self.pairs(4, {"scale": {"range": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]}})
        self.assertEqual(len(got), 1)
        self.assertIn("#2ca02c", got[0])
        self.assertEqual(self.pairs(3, {"scale": {"range": ["#1f77b4", "#9467bd", "#000000"]}})[0][:19], "#1f77b4 and #9467bd")  # no red or green in it
        okabe = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
        self.assertEqual(self.pairs(8, {"scale": {"range": okabe}}), [])
        self.assertEqual(self.pairs(2, {"scale": {"range": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]}}), [])  # two of the four are drawn

    def test_red_green_pair_knows_the_named_schemes(self):
        self.assertEqual(self.pairs(4), [])  # tableau10, the default
        self.assertIn("#f58518 and #54a24b (and 1 more pair)", self.pairs(5)[0])
        self.assertEqual(self.pairs(5, {"scale": {"scheme": "tableau10"}}), self.pairs(5))
        self.assertEqual(len(self.pairs(3, {"scale": {"scheme": "category10"}})), 1)
        self.assertEqual(len(self.pairs(3, config={"range": {"category": {"scheme": "category10"}}})), 1)
        self.assertEqual(self.pairs(3, {"scale": {"scheme": {"name": "dark2"}}}), [])
        self.assertEqual(self.pairs(3, {"scale": {"scheme": "house"}}), [])  # a scheme nobody told it about
        self.assertEqual(self.pairs(5, data={"url": "sales.csv"}), [])  # how many colours show is unknown
        self.assertEqual(len(self.pairs(5, {"scale": {"domain": list("abcde")}}, data={"url": "sales.csv"})), 1)  # the domain tells
        self.assertEqual(self.pairs(2, {"scale": {"domain": ["g0", "g1", "x", "y", "z"]}}), [])  # three of the five have no rows
        for hexes in cw._SCHEME_HEX.values():
            self.assertRegex(hexes, r"^([0-9a-f]{6}){8,12}$")

    def test_red_green_pair_is_quiet_when_something_else_tells_them_apart(self):
        for channel in ("shape", "strokeDash", "xOffset", "text", "row"):
            self.assertEqual(self.pairs(5, encoding={channel: {"field": "g", "type": "nominal"}}), [], channel)
        self.assertEqual(self.pairs(5, facet={"field": "g"}), [])
        self.assertEqual(self.pairs(5, {"scale": None}), [])  # the data holds the colours

    def test_red_green_pair_survives_odd_specs(self):
        rep = {"field": {"repeat": "column"}, "type": "quantitative"}
        self.assertEqual(len(self.pairs(5, encoding={"x": rep})), 1)
        self.assertEqual(cw.lint_colour_vision({"mark": "bar", "data": {"values": [{"g": "a"}]}, "encoding": {"color": rep}}), [])
        for scale in ({"range": []}, {"range": [[1, 0], [2, 2]]}, {"range": "category"}, {"range": ["red", "green"]}, {"scheme": []}, {"domain": []}, "x", {"range": {"field": "c"}}):
            spec = {"mark": "bar", "data": {"values": [{"g": "a"}, {"g": "b"}]}, "encoding": {"color": {"field": "g", "type": "nominal", "scale": scale}}}
            self.assertEqual(cw.lint_colour_vision(spec), [], scale)
        self.assertEqual(self.pairs(0), [])
        self.assertIsInstance(self.pairs(5, config={"range": None}), list)

    def test_grid_small_data_and_cli(self):
        spec = {"mark": "bar", "config": {"axis": {"gridColor": "#666"}},
                "data": {"values": [{"r": "a", "v": 1}, {"r": "b", "v": 2}]},
                "encoding": {"x": {"field": "r", "type": "nominal"}, "y": {"field": "v", "type": "quantitative"}}}
        self.assertTrue({"heavy-grid", "small-data"} <= self.codes(spec))
        spec["config"]["axis"]["gridColor"] = "#e5e5e5"
        self.assertNotIn("heavy-grid", self.codes(spec))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"
            spec["encoding"]["y"]["scale"] = {"zero": False}
            p.write_text(json.dumps(spec), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cw.main(["--strict", "lint", str(p)]), 1)

    def test_ware_colour_checks(self):
        spec = {"mark": "point", "title": self.SRC, "data": {"values": [{"a": i, "b": i, "g": "xy"[i % 2]} for i in range(30)]},
                "encoding": {"x": {"field": "a", "type": "quantitative"}, "y": {"field": "b", "type": "quantitative"},
                             "color": {"field": "g", "type": "nominal", "scale": {"range": ["#ffdd00", "#1f77b4"]}}}}
        self.assertIn("low-contrast-mark", self.codes(spec))
        spec["mark"] = {"type": "point", "stroke": "#333"}
        self.assertNotIn("low-contrast-mark", self.codes(spec))
        spec["mark"] = "point"
        spec["encoding"]["color"]["scale"]["range"] = ["#b8860b", "#1f77b4"]
        self.assertEqual(self.codes(spec), set())
        bar = json.loads(json.dumps(self.GOOD))
        bar["encoding"]["color"] = {"field": "g", "type": "nominal", "scale": {"range": ["#0000cc", "#ffbb78"]}}
        self.assertIn("heavy-fill", self.codes(bar))
        bar["encoding"]["color"]["scale"]["range"] = ["#aec7e8", "#ffbb78"]
        self.assertNotIn("heavy-fill", self.codes(bar))
        bar["encoding"]["color"] = {"field": "v", "type": "quantitative", "scale": {"scheme": "rainbow"}}
        self.assertIn("rainbow-scale", self.codes(bar))
        bar["encoding"]["color"]["scale"]["scheme"] = "viridis"
        self.assertNotIn("rainbow-scale", self.codes(bar))

    def test_book_lints_on_fixtures(self):
        """Each bad fixture trips its own lint and only it; every good fixture lints clean (Build 2026-11-20)."""
        folder = FIX / "lint"
        bad = sorted(folder.glob("bad-*.vl.json"))
        self.assertGreaterEqual(len(bad), 9)
        for f in bad:
            code = f.name[len("bad-"):-len(".vl.json")]
            self.assertEqual(self.codes(json.loads(f.read_text(encoding="utf-8"))), {code}, f.name)
        for f in sorted(folder.glob("good-*.vl.json")):
            self.assertEqual(self.codes(json.loads(f.read_text(encoding="utf-8"))), set(), f.name)

    def test_book_lint_edges(self):
        line = {"mark": "line", "title": self.SRC, "data": {"values": [{"q": q, "v": i} for i, q in enumerate(["Q1", "Q2", "Q3", "Q4", "Q1", "Q2"])]},
                "encoding": {"x": {"field": "q", "type": "nominal"}, "y": {"field": "v", "type": "quantitative"}}}
        self.assertNotIn("line-over-categories", self.codes(line))  # quarters are ordered
        plan = json.loads(json.dumps(self.GOOD))
        for r in plan["data"]["values"]:
            r["plan"] = "Pro"
        self.assertNotIn("forecast-as-actual", self.codes(plan))  # a 'plan' column is not a forecast
        cfg = json.loads(json.dumps(self.GOOD))
        cfg["config"] = {"axisX": {"labelAngle": 90}}
        self.assertIn("angled-tick-labels", self.codes(cfg))
        off = json.loads(json.dumps(self.GOOD))
        off["encoding"]["color"] = {"field": "k", "type": "nominal", "legend": None}
        for r in off["data"]["values"]:
            r["k"] = "one"
        self.assertNotIn("legend-single-series", self.codes(off))

    def test_pick_cautions(self):
        self.assertTrue(any(w.startswith("precision-on-area") for w in cw.pick_cautions("choropleth", "spatial", "which county has the highest rate")))
        self.assertTrue(any(w.startswith("map-not-needed") for w in cw.pick_cautions("choropleth", "spatial", "sales by product category")))
        self.assertEqual(cw.pick_cautions("choropleth", "spatial", "geographic pattern of rainfall across counties"), [])
        self.assertEqual(cw.pick_cautions("bar", "magnitude", "compare sales by region"), [])
        rc, out = run("--json", "pick", "--question", "bubble chart: how much more do the big firms earn")
        bub = [p for p in json.loads(out)["picks"] if p["slug"] == "bubble"]
        self.assertTrue(bub and any("precision-on-area" in w for w in bub[0]["warnings"]))

    def test_build_log_y_partial_from(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "p.vl.json"
            rc, _ = run("build", "--chart", "line", "--target", "vega-lite", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price",
                        "--log-y", "--partial-from", "2026-05-01", "--out", str(out))
            self.assertEqual(rc, 0)
            spec = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(spec["encoding"]["y"]["scale"], {"type": "log"})
            self.assertIn("log scale", spec["encoding"]["y"]["title"])
            self.assertEqual(spec["encoding"]["strokeDash"]["scale"]["domain"], ["complete", "partial"])
            self.assertEqual(self.codes(spec) & {"log-axis-unexplained"}, set())

    def test_build_source_forecast_highlight(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "f.vl.json"
            rc, _ = run("build", "--chart", "line", "--target", "vega-lite", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price",
                        "--source", "Example Bureau, 2026", "--forecast-from", "2026-05-01", "--highlight-latest", "--out", str(out))
            self.assertEqual(rc, 0)
            spec = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(spec["title"]["subtitle"], "Source: Example Bureau, 2026")
            vals = spec["data"]["values"]
            self.assertEqual(sum(1 for r in vals if r["phase"] == "forecast" and r["date"] == "2026-04-01"), 1)  # join point repeated
            self.assertIn("strokeDash", spec["layer"][0]["encoding"])
            self.assertEqual(len(spec["layer"][1]["data"]["values"]), 1)
            self.assertEqual(self.codes(spec) & {"forecast-as-actual", "source-in-image"}, set())
            rc, _ = run("build", "--chart", "bar", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales",
                        "--forecast-from", "x", "--out", str(out))
            self.assertEqual(rc, 1)  # forecast is for lines only

    def test_small_multiples_nominal_x_gets_bars(self):
        rc, out = run("build", "--chart", "small-multiples", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--series", "product")
        spec = json.loads(out)
        self.assertEqual(spec["spec"]["mark"], "bar")
        self.assertNotIn("line-over-categories", self.codes(spec))


class Round7Tests(unittest.TestCase):
    """Few 2006, Knaflic 2015, Cairo 2019, Abbott 2024, Dale 2016 (round 7, 2026-11-21)."""

    def codes(self, spec):
        return {f["code"] for f in cw.lint_vega_lite(spec)}

    def hl(self, rng):
        rows = [{"m": f"2025-{i:02d}-01", "t": t, "v": i + j} for i in range(1, 13) for j, t in enumerate("ABCDE")]
        return {"mark": "line", "title": LintTests.SRC, "data": {"values": rows},
                "encoding": {"x": {"field": "m", "type": "temporal"}, "y": {"field": "v", "type": "quantitative"},
                             "color": {"field": "t", "type": "nominal", "scale": {"domain": list("ABCDE"), "range": rng}}}}

    def test_highlight_too_much(self):
        self.assertIn("highlight-too-much", self.codes(self.hl(["#767676", "#d62728", "#1f77b4", "#ff7f0e", "#767676"])))
        self.assertNotIn("highlight-too-much", self.codes(self.hl(["#767676", "#767676", "#1f77b4", "#767676", "#767676"])))

    def test_adjacent_contrast_needs_a_real_stack(self):
        spec = json.loads((FIX / "lint" / "bad-adjacent-contrast.vl.json").read_text(encoding="utf-8"))
        spec["encoding"]["color"]["field"] = "absent"
        self.assertNotIn("adjacent-contrast", self.codes(spec))

    def test_axis_label_contrast(self):
        spec = json.loads(json.dumps(LintTests.GOOD))
        spec["config"] = {"axis": {"labelColor": "#aaaaaa"}}
        self.assertIn("text-contrast", self.codes(spec))
        spec["config"]["axis"]["labelColor"] = "#555555"
        self.assertNotIn("text-contrast", self.codes(spec))

    def test_dashboard_cross_checks(self):
        a = json.loads((FIX / "lint" / "good-stacked-stroke.vl.json").read_text(encoding="utf-8"))
        b = json.loads(json.dumps(a))
        b["encoding"]["color"]["scale"]["range"] = ["#ff7f0e", "#1f77b4"]
        b["mark"] = "area"
        codes = {f["code"] for f in cw.lint_dashboard([("a", {"vconcat": [a, b]})])}
        self.assertEqual(codes, {"colour-drift", "colour-collision", "mixed-media"})
        self.assertEqual(cw.lint_dashboard([("a", a), ("b", json.loads(json.dumps(a)))]), [])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "board.vl.json"
            p.write_text(json.dumps({"vconcat": [a, b]}), encoding="utf-8")
            rc, out = run("lint", "--dashboard", str(p))
            self.assertEqual(rc, 0)
            self.assertIn("colour-drift", out)
            self.assertIn("mixed-media", out)

    def test_data_checks(self):
        rc, out = run("data", str(FIX / "dirty.csv"))
        w = {x["code"]: x for x in json.loads(out)["warnings"]}
        self.assertEqual(set(w), {"bad-dates", "mixed-types", "blank-strings", "duplicate-keys", "fallback-value"})
        self.assertIn("rows 6", w["bad-dates"]["message"])
        self.assertEqual(rc, 1)  # --strict: bad dates and duplicate keys stop the build
        for f in ("sales.csv", "prices.csv", "waterfall.csv"):
            rc, out = run("data", str(FIX / f))
            self.assertEqual((rc, json.loads(out)["warnings"]), (0, []), f)


class TableTests(unittest.TestCase):
    """Few 2012: tables built and checked, panels in order; Rey, Arribas-Bel and Wolf 2023: one set of classes per map series."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def csv(self, text, name="t.csv"):
        (self.tmp / name).write_text(text, encoding="utf-8")
        return str(self.tmp / name)

    def table(self, data, *argv, target="markdown", rc=0):
        err = io.StringIO()
        with mock.patch("sys.stderr", err):
            got, out = run("build", "--chart", "table", "--target", target, "--data", data, *argv)
        self.assertEqual(got, rc, out)
        self.notes = err.getvalue()
        return out

    def lint(self, text, *argv):
        p = self.tmp / "n.md"
        p.write_bytes(text.encode("utf-8"))
        rc, out = run("--json", "lint", str(p), *argv)
        return rc, [(f["code"], int(f["spec"].rsplit(":", 1)[1])) for f in json.loads(out)["findings"]]

    def test_numbers_line_up_and_words_stay_words(self):
        data = self.csv('plant,cost,wait,growth,opened,lead\nOslo,1284.5,12 ms,4.2%,1998,R. Holm\n"A|B <Sons>",98200.25,300 ms,-1.1%,2016,\nQuito,,7 ms,12%,2020,S. Rao\n')
        out = self.table(data, "--x", "plant", "--y", "cost,wait,growth,opened,lead", "--title", "Costs", "--source", "Ledger, 2026")
        self.assertEqual(out.splitlines(), [
            "**Costs**", "",
            "| plant | cost | wait (ms) | growth | opened | lead |",
            "|---|---:|---:|---:|---|---|",
            r"| A\|B &lt;Sons> | 98,200.25 | 300 | -1.1% | 2016 |  |",
            "| Oslo | 1,284.50 | 12 | 4.2% | 1998 | R. Holm |",
            "| Quito | – | 7 | 12.0% | 2020 | S. Rao |",
            "", "Source: Ledger, 2026"])
        self.assertIn("| Oslo | 1,285 |", self.table(data, "--x", "plant", "--y", "cost", "--decimals", "0"))  # half goes up, as in a spreadsheet
        kept = self.table(data, "--x", "plant", "--y", "cost", "--flag", "keepOrder")
        self.assertLess(kept.index("Oslo"), kept.index("Sons"))

    def test_long_tails_are_cut_and_said(self):
        out = self.table(self.csv("m,loss\na,0.123456789\nb,0.0123456789\n"), "--x", "m", "--y", "loss")
        self.assertIn("| a | 0.1235 |\n| b | 0.0123 |", out)
        self.assertIn("rounded from 10 to 4 decimals", self.notes)

    def test_crosstab_order_and_totals(self):
        data = self.csv("team,year,cost\nA,2025,3\nB,2025,20\nA,2024,4\nB,2024,1\nC,2025,9\n")
        out = self.table(data, "--x", "team", "--series", "year", "--y", "cost", "--flag", "total")
        self.assertEqual(out.splitlines(), ["| team | 2024 | 2025 | Total |", "|---|---:|---:|---:|", "| B | 1 | 20 | 21 |", "| C | – | 9 | 9 |",
                                            "| A | 4 | 3 | 7 |", "| **Total** | **5** | **32** | **37** |"])
        rates = self.table(self.csv("team,error rate,cost\nA,0.1,3\nB,0.2,20\n"), "--x", "team", "--y", "error rate,cost", "--flag", "total")
        self.assertIn("| **Total** |  | **23** |", rates)
        self.assertIn("no total for 'error rate'", self.notes)
        gaps = self.table(self.csv("team,year,error rate\nA,2024,4%\nA,2025,4%\nB,2025,6%\n"), "--x", "team", "--series", "year", "--y", "error rate")
        self.assertLess(gaps.index("| B |"), gaps.index("| A |"))  # 6% ranks above 4% although A has two years
        means = self.table(self.csv("team,score\nA,3\nA,4\nB,9\n"), "--x", "team", "--y", "score", "--agg", "mean", "--flag", "total")
        self.assertEqual(means.splitlines()[2:], ["| B | 9.0 |", "| A | 3.5 |"])
        self.assertIn("averages do not add up", self.notes)

    def test_dates_with_slashes_run_by_time(self):
        def heads(days):
            data = self.csv("shop,day,sold\n" + "".join(f"{s},{d},{i}\n" for s in "AB" for i, d in enumerate(days)))
            return self.table(data, "--x", "shop", "--series", "day", "--y", "sold").splitlines()[0].strip("| ").split(" | ")[1:]
        self.assertEqual(heads(["1/1/2024", "9/1/2023", "10/1/2023"]), ["9/1/2023", "10/1/2023", "1/1/2024"])
        self.assertEqual(heads(["5/1/24", "31/12/23", "28/2/24"]), ["31/12/23", "5/1/24", "28/2/24"])  # a first number over 12 is a day
        self.assertEqual(heads(["2024-02", "2023-11"]), ["2023-11", "2024-02"])

    def test_a_column_named_twice_is_not_added_twice(self):
        self.assertIn("| b | 2 |", self.table(self.csv("k,v\na,1\nb,2\n"), "--x", "k", "--y", "v, v,"))
        self.assertEqual(self.notes, "")

    def test_a_measure_that_falls_back_to_text_says_why(self):
        self.assertIn("| a | 3 |", self.table(self.csv("k,v\na,3\nb,4\nc,\"3,5\"\n"), "--x", "k", "--y", "v"))
        self.assertIn("'v' is printed as text, because '3,5' is not", self.notes)
        self.table(self.csv("k,v\na,red\nb,4\nc,blue\n"), "--x", "k", "--y", "v")
        self.assertEqual(self.notes, "")  # words with a number among them are words

    def test_html_and_terminal(self):
        data = self.csv("plant,cost\nOslo,12.5\nA & B,1300\n")
        page = self.tmp / "p.html"
        self.table(data, "--x", "plant", "--y", "cost", "--title", "A <b> & c", "--html", "--out", str(page), target="html")
        text = page.read_text(encoding="utf-8")
        for part in ("<title>A &lt;b&gt; &amp; c</title>", "<caption>A &lt;b&gt; &amp; c</caption>", '<th scope="col" class="n">cost</th>',
                     '<tr><th scope="row">A &amp; B</th><td class="n">1,300.0</td></tr>', "tabular-nums",
                     ".cw-table tfoot{display:table-row-group}"):  # else the grand total prints at the foot of every page
            self.assertIn(part, text)
        self.assertEqual(self.table(data, "--x", "plant", "--y", "cost", target="terminal"), "plant     cost\n──────────────\nA & B  1,300.0\nOslo      12.5\n")
        wide = self.table(self.csv("city,pop\n東京,14\nRome,3\n"), "--x", "city", "--y", "pop", target="terminal")
        self.assertEqual(wide, "city  pop\n─────────\n東京   14\nRome    3\n")  # each of the two letters fills two columns

    def test_markdown_names_the_mermaid_target(self):
        self.assertIn("--chart table", run("show", "table", "--section", "build", "--target", "markdown")[1])
        args = ("build", "--chart", "line", "--data", str(FIX / "prices.csv"), "--x", "date", "--y", "price", "--target")
        self.assertEqual(run(*args, "markdown"), run(*args, "mermaid"))

    def test_table_refusals(self):
        data = self.csv("team,year,cost,n\nA,2025,3,1\nA,2025,4,1\n")
        self.assertIn("give one --y", self.table(data, "--x", "team", "--series", "year", "--y", "cost,n", rc=1))
        self.assertIn("combine them", self.table(data, "--x", "team", "--y", "cost", "--agg", "none", rc=1))
        self.assertIn("'margin' is a rate", self.table(self.csv("team,margin\nA,10%\nA,20%\n", "m.csv"), "--x", "team", "--y", "margin", rc=1))
        self.assertIn("'absent' not in", self.table(data, "--x", "team", "--y", "cost,absent", rc=1))
        self.assertIn("markdown, html and terminal", self.table(data, "--x", "team", "--y", "cost", target="docx", rc=1))

    def test_markdown_lint(self):
        good = "| m | ms | sha | year |\n|---|---:|---|---|\n| a | 1.50 | 12 | 2024 |\n| b | 12.25 | 7 | 2025 |\n| c | 3.00 | 9 | 2026 |\n"
        self.assertEqual(self.lint(good.replace("sha", "id")), (0, []))
        self.assertEqual(self.lint(good.replace("---:", ":---:").replace("sha", "id")), (0, [("number-left", 2)]))
        self.assertEqual(self.lint(good.replace("1.50", "1.5").replace("sha", "id")), (0, [("mixed-decimals", 1)]))
        self.assertEqual(self.lint("| m | size |\n|---|---:|\n| a | 900 KB |\n| b | 1.2 MB |\n| c | 3 MB |\n")[1], [("mixed-units", 1)])
        left = good.replace("---:", "---").replace("sha", "id")
        self.assertEqual(self.lint("".join("> " + ln for ln in left.splitlines(True))), (0, [("number-left", 2)]))
        self.assertEqual(self.lint(left.replace("|---|---|---|---|", "\t|\t".join(["---"] * 4))), (0, [("number-left", 2)]))
        self.assertEqual(self.lint("| Function | GPIO |\n|---|---|\n| LED | 13 |\n| Relay | 12 |\n| Button | 0 |\n"), (0, []))  # a pin is a name, not an amount
        self.assertEqual(self.lint("| State | Value | statusCode |\n|---|---|---|\n| off | 0 | 200 |\n| on | 1 | 404 |\n| idle | 2 | 503 |\n"), (0, []))  # neither is a step of a scale
        self.assertEqual(self.lint(left.replace("1.50", "`1`").replace("12.25", "`-1`").replace("3.00", "`7.0`")), (0, []))  # defaults of a function, not measurements
        self.assertEqual(self.lint("```\n" + good.replace("---:", "---") + "```\n"), (0, []))  # a sample of a table is not a table
        self.assertEqual(self.lint("| Key | Use |\n|---|---|\n| `a|b` | lost |\n| c | kept |\n"), (1, [("lost-cells", 3)]))

    def test_markdown_fix_touches_nothing_else(self):
        text = "Text | with 5\r\n\r\n| m | ms |\r\n| :-- | :--: |\r\n| `a|b` | 1 |\r\n| `c\\|d` | 22 |\r\n| e | 3 |\r\n| f | 4 |\r\nx | 5 | z\r\n"
        rc, found = self.lint(text, "--fix")
        self.assertEqual((self.tmp / "n.md").read_bytes().decode("utf-8"), text.replace(":--:", "---:").replace("`a|b`", "`a\\|b`"))
        self.assertEqual((rc, found), (1, [("lost-cells", 9)]))  # a row nobody can repair by rule
        before = (self.tmp / "n.md").read_bytes()
        rc, out = run("lint", "--fix", str(self.tmp / "n.md"), str(FIX / "lint" / "good-stacked-stroke.vl.json"))
        self.assertEqual((self.tmp / "n.md").read_bytes(), before)
        self.assertRegex(out, r"n\.md:9: fail: lost-cells")

    def test_small_multiples_order_and_columns(self):
        rows = [f"{t},{x},{v}" for t, v in (("Admin", 1), ("Legal", 9), ("Sales", 5)) for x in ("north", "south")]
        data = self.csv("team,region,cost\n" + "\n".join(rows) + "\n")
        args = ("--chart", "small-multiples", "--data", data, "--x", "region", "--y", "cost", "--series", "team")
        spec = json.loads(run("build", "--target", "vega-lite", *args)[1])
        by_value = {"field": "cost", "op": "mean", "order": "descending"}
        self.assertEqual((spec["facet"]["sort"], spec["spec"]["encoding"]["x"]["sort"], spec["columns"]), (by_value, by_value, 3))
        self.assertNotIn("columns", spec["facet"])  # ignored there: every panel would land in one row
        self.assertIn('sort: {fx: "-y", x: "-y", reduce: "mean"}', run("build", "--target", "observable-plot", *args)[1])
        data = self.csv("q,month,cost\nQ1,2026-01,3\nQ2,2026-01,9\n")
        args = ("--chart", "small-multiples", "--data", data, "--x", "month", "--y", "cost", "--series", "q")
        self.assertNotIn("sort", json.loads(run("build", "--target", "vega-lite", *args)[1])["facet"])
        self.assertNotIn("sort", run("build", "--target", "observable-plot", *args)[1])

    def test_facet_lints(self):
        rows = [{"t": t, "x": i, "v": i} for t in ("Ash", "Elm", "Fir", "Gum", "Oak", "Yew") for i in range(5)]
        enc = {"x": {"field": "x", "type": "quantitative"}, "y": {"field": "v", "type": "quantitative"}}
        own = {"scale": {"y": "independent"}}
        spec = {"title": LintTests.SRC, "data": {"values": rows}, "facet": {"field": "t", "type": "nominal", "columns": 3}, "resolve": own,
                "spec": {"mark": "line", "encoding": enc}}
        mine = {"panel-scales", "panel-order", "facet-columns", "secondary-axis"}
        codes = lambda s: {f["code"] for f in cw.lint_vega_lite(s)} & mine
        self.assertEqual(codes(spec), mine - {"secondary-axis"})
        fixed = {**spec, "facet": {"field": "t", "type": "nominal", "sort": {"field": "v", "op": "mean"}}, "columns": 3,
                 "title": {"text": "Oaks grow", "subtitle": "Each panel has its own scale. Source: X, 2026"}}
        self.assertEqual(codes(fixed), set())
        chan = {"title": LintTests.SRC, "data": {"values": rows}, "mark": "line", "resolve": own,
                "encoding": {**enc, "facet": {"field": "t", "type": "nominal", "columns": 3}}}
        self.assertEqual(codes(chan), {"panel-scales", "panel-order"})
        groups = {**chan, "resolve": {"scale": {"x": "independent"}}, "mark": "bar", "encoding": {**chan["encoding"], "x": {"field": "x", "type": "ordinal"}}}
        self.assertEqual(codes(groups), {"panel-order"})  # categories of its own only leave out empty slots (Vega-Lite's grouped bar example)
        counts = {**chan, "encoding": {**chan["encoding"], "y": {"aggregate": "count"}}}
        self.assertEqual(codes(counts), {"panel-scales", "panel-order"})
        layered = {"title": LintTests.SRC, "data": {"values": rows}, "resolve": own, "layer": [{"mark": "line", "encoding": enc}, {"mark": "line", "encoding": enc}]}
        self.assertEqual(codes(layered), {"secondary-axis"})

    def test_data_without_field_names_is_linted(self):
        for values in ([12, 23, 47], "a\n1\n2", {"hits": [{"a": 1}]}):  # three of the official Vega-Lite examples
            spec = {"data": {"values": values}, "mark": "bar", "encoding": {"y": {"field": "data", "type": "quantitative", "bin": True}, "x": {"field": "data", "type": "nominal"}}}
            self.assertIn("missing-chart-title", {f["code"] for f in cw.lint_vega_lite(spec)})

    def test_maps_in_a_series_share_classes(self):
        def shade(field, **scale):
            return {"mark": "geoshape", "encoding": {"color": {"field": field, "type": "quantitative", "scale": {"type": "quantile", **scale}}}}
        drift = lambda *specs: [f["code"] for f in cw.lint_dashboard([(str(i), s) for i, s in enumerate(specs)]) if f["code"] == "colour-scale-drift"]
        self.assertEqual(drift(shade("rent"), shade("rent")), ["colour-scale-drift"])
        self.assertEqual(drift(shade("rent", domain=[1, 2]), shade("rent", domain=[1, 3])), ["colour-scale-drift"])
        self.assertEqual(drift(shade("rent", domain=[1, 2]), shade("rent", domain=[1, 2])), [])
        self.assertEqual(drift(shade("rent"), shade("age")), [])


class RightNumbersTests(unittest.TestCase):
    """Small files whose right chart is known by hand, for every target that can draw them."""

    REPEATED = "region,sales\nNorth,120\nNorth,80\nSouth,95\nSouth,130\n"  # 200 and 225
    MONTHS = "month,v\nJan,1200000\nFeb,\nMar,1500000\nApr,900000\n"
    BUBBLES = "x,y,s\n1,10,5\n2,20,20\n2,30,40\n"
    SPREAD = "g,v\na,1\na,2\na,9\nb,3\nb,4\nb,5\n"
    SIGNS = "k,v\nA,5\nB,-3\n"
    AGES = "age,n\n0-9,4\n10-11,7\n12-13,5\n"
    SALES = (FIX / "sales.csv").read_text(encoding="utf-8")
    PRICES = (FIX / "prices.csv").read_text(encoding="utf-8")
    BY_PRODUCT = {"x": "region", "y": "sales"}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, text, chart, target, *more, x=None, y=None):
        """exit code, stdout, stderr; x and y are the first two columns unless given"""
        path = self.tmp / "in.csv"
        path.write_text(text, encoding="utf-8")
        cols = text.split("\n")[0].split(",")
        err = io.StringIO()
        with redirect_stderr(err):
            rc, out = run("build", "--chart", chart, "--target", target, "--data", str(path), "--x", x or cols[0], "--y", y or cols[1], *more)
        return rc, out, err.getvalue()

    def make(self, *a, **k):
        rc, out, err = self.call(*a, **k)
        self.assertEqual(rc, 0, out + err)
        return out

    def test_mermaid_numbers_from_a_million_up(self):
        rc, out, err = self.call(self.MONTHS, "line", "mermaid")
        self.assertIn("line [1200000, 0, 1500000, 900000]", out)  # an exponent is a syntax error there
        self.assertIn("1 missing value written as 0", err)
        self.assertNotIn("note:", out)  # stdout is the chart and nothing else

    def test_mermaid_colours_labels_and_titles(self):
        out = self.make(self.SALES, "line", "mermaid", "--series", "product", **self.BY_PRODUCT)
        self.assertIn("plotColorPalette", out)
        self.assertIn('line "A" [120, 95, 60]', out)
        self.assertIn("showDataLabel", self.make(self.REPEATED, "bar", "mermaid", "--flag", "showData"))
        self.assertIn("title Sales up", self.make(self.REPEATED, "pie", "mermaid", "--title", "Sales up"))  # quotes would be drawn
        self.assertIn("donutHole", self.make(self.REPEATED, "donut", "mermaid"))
        self.assertIn('"Coal, hard",Power,3', self.make('a,v,b\n"Coal, hard",3,Power\n', "sankey", "mermaid", "--series", "b"))

    def test_mermaid_says_what_it_cannot_draw(self):
        self.assertIn("negative bar", self.call(self.SIGNS, "bar", "mermaid")[2])
        self.assertIn("over each other", self.call(self.SALES, "grouped-bar", "mermaid", "--series", "product", **self.BY_PRODUCT)[2])
        self.assertEqual(self.call("x,y,n\n3,0.4,a\n", "quadrant", "mermaid", "--series", "n")[0], 1)  # points are 0 to 1

    def test_repeated_rows_are_added_up_in_every_target(self):
        for target in ("mermaid", "plotly", "chartjs", "echarts", "matplotlib", "pptx", "xlsx", "gsheets", "observable-plot", "terminal", "plantuml", "vega-lite"):
            for chart in ("bar",) if target in ("terminal", "plantuml", "observable-plot") else ("bar", "pie"):
                out = self.make(self.REPEATED, chart, target)
                self.assertRegex(out, r"\b200\b", f"{chart} {target}")
                self.assertRegex(out, r"\b225\b", f"{chart} {target}")
                self.assertNotRegex(out, r"\b(80|95|130)\.0\b|[ \[](80|95|130)[,\]]", f"{chart} {target}")

    def test_rows_stay_rows_where_each_is_a_mark(self):
        for target in ("vega-lite", "plotly", "chartjs", "echarts", "matplotlib", "pptx", "xlsx", "gsheets", "observable-plot", "plantuml"):
            out = self.make(self.BUBBLES, "scatter", target)
            self.assertRegex(out, r"\b20\b", target)
            self.assertRegex(out, r"\b30\b", target)
            self.assertNotIn("50.0", out, target)  # 20 + 30
        box = json.loads(self.make(self.SPREAD, "boxplot", "plotly"))["data"][0]
        self.assertEqual((box["x"], box["y"]), (list("aaabbb"), [1, 2, 9, 3, 4, 5]))
        self.assertEqual(len(json.loads(self.make(self.SPREAD, "boxplot", "vega-lite"))["data"]["values"]), 6)

    def test_vega_lite_order_gaps_and_dates(self):
        spec = json.loads(self.make(self.MONTHS, "line", "vega-lite"))
        self.assertIn("sort", spec["encoding"]["x"])
        self.assertIsNone(spec["encoding"]["x"]["sort"])  # file order, not April, February, January
        self.assertIsNone(spec["data"]["values"][1]["v"])
        spec = json.loads(self.make("q,v\n2026-Q1,1\n2026-Q2,2\n", "line", "vega-lite"))
        self.assertNotEqual(spec["encoding"]["x"]["type"], "temporal")  # no browser reads 2026-Q1 as a date
        spec = json.loads(self.make(self.PRICES, "line", "vega-lite"))
        self.assertEqual(spec["encoding"]["x"]["type"], "temporal")
        self.assertIn("utc", json.dumps(spec["encoding"]["x"]))
        spec = json.loads(self.make("month,v,shop\nJan,1,a\nFeb,2,a\nMar,3,a\nJan,3,b\nFeb,2,b\nMar,1,b\n", "grouped-bar", "vega-lite", "--series", "shop"))
        self.assertIsNone(spec["encoding"]["x"]["sort"])
        self.assertIn("utcweek", self.make(self.PRICES, "calendar-heatmap", "vega-lite"))

    def test_bubble_sizes_reach_the_chart(self):
        for target in ("vega-lite", "plotly", "chartjs", "echarts", "pptx", "xlsx", "observable-plot"):
            size = {"chartjs": r'"r": 20'}.get(target, r"\b40\b")  # Chart.js takes a radius: the largest is 20 px
            self.assertRegex(self.make(self.BUBBLES, "bubble", target, "--series", "s"), size, target)
        radii = [p["r"] for p in json.loads(self.make(self.BUBBLES, "bubble", "chartjs", "--series", "s"))["data"]["datasets"][0]["data"]]
        self.assertAlmostEqual((radii[1] / radii[2]) ** 2, 20 / 40, places=1)  # the area follows the value, not the radius
        rc, out, _ = self.call(self.BUBBLES, "bubble", "plotly")
        self.assertEqual(rc, 1)
        self.assertIn("needs --series <size column>", out)

    def test_plotly_axes_and_dark_for_high(self):
        self.assertEqual(json.loads(self.make(self.AGES, "column", "plotly"))["layout"]["xaxis"]["type"], "category")  # 10-11 is a date to Plotly
        fig = json.loads(self.make(self.SALES, "heatmap", "plotly", "--series", "product", **self.BY_PRODUCT))
        self.assertIs(fig["data"][0]["reversescale"], True)

    def test_bars_and_areas_start_at_zero(self):
        self.assertTrue(json.loads(self.make(self.PRICES, "area", "chartjs"))["options"]["scales"]["y"]["beginAtZero"])
        self.assertIn("minimum_scale = 0", self.make(self.PRICES, "area", "pptx"))
        self.assertNotIn("minimum_scale", self.make(self.SIGNS, "column", "pptx"))
        self.assertIn("scaling.min = 0", self.make(self.PRICES, "column", "xlsx"))
        chart = json.loads(self.make(self.REPEATED, "bar", "gsheets"))["requests"][0]["addChart"]["chart"]["spec"]["basicChart"]
        self.assertEqual({s["targetAxis"] for s in chart["series"]}, {"BOTTOM_AXIS"})  # the API refuses LEFT_AXIS for a BAR series
        low = {a["position"]: a.get("viewWindowOptions", {}).get("viewWindowMin") for a in chart["axis"]}
        self.assertEqual(low, {"LEFT_AXIS": None, "BOTTOM_AXIS": 0})

    def test_negative_bars(self):
        self.assertIn("invert_if_negative = False", self.make(self.SIGNS, "column", "pptx"))
        self.assertIn("invertIfNegative = False", self.make(self.SIGNS, "column", "xlsx"))
        self.assertIn('v-axis "v" -3 --> 5', self.make(self.SIGNS, "bar", "plantuml"))

    def test_plantuml_series_colours_and_commas(self):
        out = self.make(self.SALES, "bar", "plantuml", "--series", "product", **self.BY_PRODUCT)
        self.assertEqual(len(set(re.findall(r"#[0-9a-f]{6}", out))), 2, out)
        rc, out, err = self.call('k,v\n"Paris, TX",5\nRome,3\n', "bar", "plantuml")
        self.assertIn("h-axis [Paris; TX, Rome]", out)
        self.assertIn("comma", err)

    def test_observable_plot_dates_have_no_text_domain(self):
        self.assertNotIn("domain", self.make(self.PRICES, "line", "observable-plot"))
        self.assertIn('domain: ["Jan", "Feb", "Mar", "Apr"]', self.make(self.MONTHS, "line", "observable-plot"))

    def test_an_empty_cell_is_a_gap(self):
        self.assertIn("nan", self.make(self.MONTHS, "line", "matplotlib"))
        self.assertIn("no value", self.make(self.MONTHS, "bar", "terminal"))
        self.assertIsNone(json.loads(self.make(self.MONTHS, "line", "chartjs"))["data"]["datasets"][0]["data"][1])

    def test_scripts_run(self):
        for target, module, ending in (("pptx", "pptx", "pptx"), ("xlsx", "openpyxl", "xlsx"), ("matplotlib", "matplotlib", "png")):
            try:
                __import__(module)
            except ImportError:
                continue
            for chart, text, more in (("scatter", self.BUBBLES, ()), ("bubble", self.BUBBLES, ("--series", "s")), ("column", self.SIGNS, ()), ("line", self.MONTHS, ())):
                if target == "matplotlib" and chart == "bubble":
                    continue
                file, script = self.tmp / f"{chart}.{ending}", self.tmp / "s.py"
                script.write_text(self.make(text, chart, target, *more, "--png", str(file)), encoding="utf-8")
                done = subprocess.run([sys.executable, str(script)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
                self.assertEqual(done.returncode, 0, f"{target} {chart}: {done.stdout}")
                self.assertTrue(file.exists())

    def test_columns_that_are_missing(self):
        path = self.tmp / "v.csv"
        path.write_text("v\n1\n2\n2\n", encoding="utf-8")
        rc, out = run("build", "--chart", "histogram", "--target", "vega-lite", "--data", str(path), "--x", "v")
        self.assertEqual(rc, 0, out)
        err = io.StringIO()
        with self.assertRaises(SystemExit) as stop, redirect_stderr(err):
            run("build", "--chart", "line", "--target", "vega-lite", "--data", str(path), "--x", "v")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("--y", err.getvalue())
        rc, out, _ = self.call(self.SALES, "heatmap", "echarts", **self.BY_PRODUCT)
        self.assertEqual(rc, 1)
        self.assertIn("note: heatmap needs --series <row column>", out)

    def test_render_takes_a_relative_input(self):
        (self.tmp / "out").mkdir()  # the script runs in the output folder, so its own path must not be read from there
        (self.tmp / "s.py").write_text("open('a.png', 'wb').write(b'x')", encoding="utf-8")
        done = subprocess.run([sys.executable, str(ROOT / "scripts/cw.py"), "--strict", "render", "--target", "matplotlib", "--in", "s.py",
                               "--out", str(self.tmp / "out" / "a.png")], cwd=str(self.tmp), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertTrue((self.tmp / "out" / "a.png").exists())

    def _render(self, source, target="mermaid", out="o.png", err="", code=0):
        """cw.py render with a stand-in for the renderer: it copies what it was given to where the real one writes."""
        seen = []

        def fake(cmd, **kw):
            i = Path(cmd[cmd.index("-i") + 1] if target == "mermaid" else cmd[-1])
            seen.append(i.read_text(encoding="utf-8"))
            if not code:
                to = Path(cmd[cmd.index("-o") + 1])
                (to if target == "mermaid" else to / (i.stem + ".png")).write_text(seen[-1], encoding="utf-8")
            return subprocess.CompletedProcess(cmd, code, "", err)

        buf = io.StringIO()
        with mock.patch.object(cw, "_which", lambda *n: n[0]), mock.patch.object(cw.subprocess, "run", fake), redirect_stdout(buf):
            rc = cw.main(["render", "--target", target, "--in", str(source), "--out", str(self.tmp / out)])
        return rc, buf.getvalue(), seen

    def test_render_leaves_the_users_files_alone(self):
        fenced = "```mermaid\ngraph LR; a --> b\n```\n"
        own, notes, beside = self.tmp / "own.mmd", self.tmp / "notes.md", self.tmp / "notes.mmd"
        own.write_text(fenced, encoding="utf-8")  # what `build --target mermaid --out own.mmd` writes
        notes.write_text("text\n\n" + fenced, encoding="utf-8")
        beside.write_text("mine", encoding="utf-8")
        for source in (own, notes):
            was = source.read_text(encoding="utf-8")
            rc, _, seen = self._render(source, out=f"{source.suffix[1:]}.png")  # two pictures: the clock may stand still between two writes of one
            self.assertEqual((rc, seen), (0, ["graph LR; a --> b\n"]))
            self.assertEqual(source.read_text(encoding="utf-8"), was)
        self.assertEqual(beside.read_text(encoding="utf-8"), "mine")

    def test_render_plantuml_into_another_folder(self):
        (self.tmp / "out").mkdir()
        source, earlier = self.tmp / "s.puml", self.tmp / "s.png"
        source.write_text("@startuml", encoding="utf-8")
        earlier.write_text("an earlier picture", encoding="utf-8")
        rc, out, _ = self._render(source, "plantuml", "out/final.png")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.tmp / "out/final.png").read_text(encoding="utf-8"), "@startuml")
        self.assertEqual(earlier.read_text(encoding="utf-8"), "an earlier picture")

    def test_a_failed_render_says_why_and_exits_1(self):
        source = self.tmp / "bad.mmd"
        source.write_text("bar [1.2e+06]", encoding="utf-8")
        trace = "".join(f"    at async Page{i}.$eval (file:///somewhere/node_modules/puppeteer/Page.js:{i}:20)\n" for i in range(30))
        rc, out, _ = self._render(source, err="\nError: Parse error on line 4:\n..bar [1.2e+0\nParser.parseError (https://x.invalid/a.mjs:1:2)\n" + trace, code=1)
        self.assertEqual((rc, out), (1, "Error: Parse error on line 4:\n..bar [1.2e+0\n"))
        rc, out, _ = self._render(self.tmp / "missing.mmd")
        self.assertEqual(rc, 1, out)

    def test_an_older_picture_is_not_a_success(self):
        script, png = self.tmp / "s.py", self.tmp / "a.png"
        script.write_text("pass", encoding="utf-8")
        png.write_text("old", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cw.main(["render", "--target", "matplotlib", "--in", str(script), "--out", str(png)])
        self.assertEqual(rc, 1)
        self.assertIn("from an earlier run", buf.getvalue())

    def test_build_exits_1_when_the_file_it_was_asked_for_is_missing(self):
        args = ["build", "--chart", "chord", "--target", "mermaid", "--in", str(FIX / "sales.csv"), "--x", "region", "--y", "sales"]
        for extra, want in (([], 0), (["--out", str(self.tmp / "c.mmd")], 1)):
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(cw.main(args + extra), want, extra)

    def test_png_is_not_silently_ignored(self):
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            cw.main(["build", "--chart", "bar", "--target", "vega-lite", "--data", str(FIX / "sales.csv"), "--x", "region", "--y", "sales", "--png", "a.png"])
        self.assertIn("render --target vega-lite", err.getvalue())

    def test_a_reader_that_stops_early_is_no_error(self):
        p = subprocess.Popen([sys.executable, str(ROOT / "scripts/cw.py"), "show", "bar"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p.stdout.close()  # what `| head -1` does once it has its line
        err = p.stderr.read()
        p.stderr.close()
        self.assertEqual((p.wait(), err), (0, b""))

    def test_rewritten_files_keep_their_line_ends(self):
        for end in ("\n", "\r\n"):
            f = self.tmp / "page.md"
            f.write_bytes(f"a{end}b{end}".encode())
            cw._rewrite(f, "a\nb\nc\n")
            self.assertEqual(f.read_bytes(), f"a{end}b{end}c{end}".encode())

    def test_label_order_and_even_dates_lint(self):
        def codes(x, labels):
            rows = [{"k": k, "v": i} for i, k in enumerate(labels)]
            return {f["code"] for f in cw.lint_vega_lite({"mark": "line", "title": "t", "data": {"values": rows},
                    "encoding": {"x": {"field": "k", **x}, "y": {"field": "v", "type": "quantitative"}}})}
        months = ["Jan", "Feb", "Mar", "Apr"]
        self.assertIn("label-order", codes({"type": "nominal"}, months))
        self.assertNotIn("label-order", codes({"type": "nominal", "sort": None}, months))
        self.assertNotIn("label-order", codes({"type": "nominal"}, ["b", "a", "d", "c"]))
        self.assertNotIn("uneven-time", codes({"type": "ordinal"}, ["2020", "2021", "2022", "2023"]))
        self.assertIn("uneven-time", codes({"type": "ordinal"}, ["2020", "2021", "2025", "2026"]))


class HelpTests(unittest.TestCase):
    def silent(self, parser, path):
        out = []
        for act in parser._actions:
            if isinstance(act, argparse._SubParsersAction):
                told = {c.dest for c in act._choices_actions if c.help}
                for name, sub in act.choices.items():
                    out += [f"{path} {name}"] * (name not in told) + self.silent(sub, f"{path} {name}")
            elif not act.help:
                out.append(f"{path} {'/'.join(act.option_strings) or act.dest}")
        return out

    def test_every_command_and_option_says_what_it_does(self):
        self.assertEqual(self.silent(cw._parser(), "cw.py"), [])

    def test_so_does_the_gallery_script(self):
        sys.path.insert(0, str(ROOT / "dev"))
        import build_gallery
        with mock.patch.object(argparse.ArgumentParser, "parse_args", autospec=True, side_effect=lambda parser, argv=None: (_ for _ in ()).throw(LookupError(parser))):
            with self.assertRaises(LookupError) as caught:
                build_gallery.main(["check"])
        self.assertEqual(self.silent(caught.exception.args[0], "build_gallery.py"), [])


class ModelledValueTests(unittest.TestCase):
    """data warnings future-dates and filled-in: forecasts and interpolated rows that a CSV does not mark."""

    TODAY = datetime.date(2026, 12, 22)
    REAL = [103, 131, 118, 160, 149, 197, 171, 222, 260, 214, 301, 287, 335, 318, 390, 371, 402, 455, 431, 508, 490]

    def warn(self, rows, cols=("year", "v")):
        rows = [dict(zip(cols, map(str, r))) for r in rows]
        return {w["code"]: w["message"] for w in cw.data_checks(list(cols), rows, self.TODAY)}

    def filled(self, step, growth=False, digits=0, scale=1000):
        real, out = [v * scale for v in self.REAL], []
        for i in range(len(real)):
            a = i - i % step
            b = min(a + step, len(real) - 1)
            f = (i - a) / (b - a) if b > a else 0
            out.append(round(real[a] * (real[b] / real[a]) ** f if growth else real[a] + (real[b] - real[a]) * f, digits))
        return [(2000 + i, v) for i, v in enumerate(out)]

    def test_measured_series_is_quiet(self):
        self.assertEqual(self.warn([(2000 + i, v * 1000) for i, v in enumerate(self.REAL)]), {})

    def test_filled_between_points(self):
        for step in (4, 5, 10):
            for growth in (False, True):
                self.assertIn("filled-in", self.warn(self.filled(step, growth)), (step, growth))
        self.assertIn("straight line", self.warn(self.filled(5))["filled-in"])
        self.assertIn("growth rate", self.warn(self.filled(10, True))["filled-in"])

    def test_rows_in_any_order_and_per_series(self):
        rows = [(y, v, "a") for y, v in self.filled(5)] + [(2000 + i, v * 1000, "b") for i, v in enumerate(self.REAL)]
        w = self.warn(rows[::-1], ("year", "v", "who"))
        self.assertIn("in 1 series", w["filled-in"])

    def test_counters_plans_coarse_and_short_columns_are_quiet(self):
        self.assertEqual(self.warn([(2000 + i, 500 + 40 * i) for i in range(20)]), {})     # one line, end to end
        self.assertEqual(self.warn([(2000 + i, i // 2) for i in range(20)]), {})           # rounding hides the shape
        self.assertEqual(self.warn([(2000 + i, 100) for i in range(9)]), {})               # flat
        self.assertEqual(self.warn(self.filled(5)[:4]), {})
        rows = [(2000 + i % 10, "ab"[i // 10], 100 * i, v) for i, v in enumerate(self.REAL[:20])]
        self.assertEqual(self.warn(rows, ("year", "who", "row", "v")), {})                 # a row number over two series

    def test_odd_cells_do_not_crash(self):
        rows = [(2000 + i, v) for i, v in enumerate(["", "0", "nan", "inf", "-5", "1e3", "1,200", "7", "8", "9"])]
        self.assertNotIn("filled-in", self.warn(rows))
        self.assertEqual(self.warn([]), {})

    def test_future_dates(self):
        w = self.warn([(2020 + i, v) for i, v in enumerate(self.REAL[:9])])
        self.assertIn("2 rows are dated after today, the first 2027", w["future-dates"])
        self.assertIn("--forecast-from 2027", w["future-dates"])
        self.assertEqual(self.warn([(f"2026-{m:02d}", self.REAL[m]) for m in range(1, 13)]), {})
        self.assertIn("future-dates", self.warn([("2026-12-22", 3), ("2026-12-23", 9)], ("day", "v")))
        self.assertEqual(self.warn([(2100, 3), (3100, 9), (1450, 4)], ("users", "v")), {})  # four digits, not years

    def test_future_quarters_and_slash_dates(self):
        w = self.warn([(f"{2024 + i // 4}-Q{i % 4 + 1}", v) for i, v in enumerate(self.REAL[:20])], ("quarter", "v"))
        self.assertIn("8 rows are dated after today, the first 2027-Q1", w["future-dates"])
        self.assertIn("--forecast-from 2027-Q1", w["future-dates"])
        self.assertEqual(self.warn([("2026-Q3", 3), ("2026-Q4", 9)], ("quarter", "v")), {})  # the running quarter
        w = self.warn([(f"{i % 12 + 1}/1/{2026 + i // 12}", v) for i, v in enumerate(self.REAL[:20])], ("date", "v"))
        self.assertIn("8 rows are dated after today, the first 1/1/2027", w["future-dates"])
        self.assertIn("YYYY-MM-DD", w["future-dates"])  # --forecast-from compares slash dates as text
        self.assertEqual(self.warn([("31/10/2026", 3), ("5/12/2026", 9)], ("date", "v")), {})  # the day leads
        self.assertIn("first 23/12/2026", self.warn([("22/12/2026", 3), ("23/12/2026", 9)], ("date", "v"))["future-dates"])

    def test_slash_dates_are_put_in_time_order(self):
        rows = [(f"{i % 12 + 1}/1/{2020 + i // 12}", v) for i, (_, v) in enumerate(self.filled(5))]
        self.assertIn("straight line", self.warn(rows, ("date", "v"))["filled-in"])

    def test_a_counter_with_gaps_is_quiet(self):
        days = [(datetime.date(2026, 1, 1) + datetime.timedelta(i)).isoformat() for i in range(30)]
        for start in (100000, 100001):
            for gaps in ((15,), (4, 15, 22)):
                rows = [(d, start + 100 * i + sum(550 for g in gaps if i > g)) for i, d in enumerate(days)]
                self.assertEqual(self.warn(rows, ("day", "ticket")), {}, (start, gaps))
        tail = self.REAL[:10] + [490 + 25 * i for i in range(20)]  # measured, then projected
        self.assertIn("filled-in", self.warn(list(zip(days, tail)), ("day", "v")))

    def test_long_flat_and_slow_columns_take_linear_work(self):
        reads = [0]

        class Counted(list):
            def __getitem__(self, k):
                reads[0] += 1
                return super().__getitem__(k)

        n = 4000
        for vals, tol in (([0.0] * (n - 1) + [1.0], 0.5), ([round(20 + i / 2000, 1) for i in range(n)], 0.05)):
            reads[0] = 0
            self.assertEqual(cw._filled_runs(Counted(vals), tol), [])
            self.assertLess(reads[0], 100 * n)  # one pass per row would be millions
        flat_then_ramp = [0.0] * 1000 + [30.0 * i for i in range(1, 9)]
        self.assertEqual(cw._filled_runs(flat_then_ramp, 0.5), [(999, 1007)])  # the ramp after it is still found


class DirectoryTests(unittest.TestCase):
    def test_the_directory_copy_is_current(self):
        done = subprocess.run([sys.executable, str(ROOT / "dev/build_directory.py"), "--check"], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stdout)


class RoundedValueTests(unittest.TestCase):
    """Every bar of a histogram holds the same number of possible values."""

    bars = bars_or_none = staticmethod(lambda vals: cw._bars(vals))

    def test_the_width_is_a_multiple_of_the_step(self):
        import random
        r = random.Random(4)
        for step, top in ((1, 99), (0.5, 60), (0.1, 90), (7, 80), (0.25, 400), (5, 300)):
            vals = [round(step * r.randint(0, top), 2) for _ in range(400)]
            edges, width, _ = self.bars(vals)
            self.assertAlmostEqual(width / step, round(width / step), msg=str(step))
            self.assertLessEqual(len(edges), 91)
            self.assertTrue(edges[0] <= min(vals) and max(vals) <= edges[-1])
            held = [sum(a <= round(step * i, 2) < b for i in range(-200, 1200)) for a, b in zip(edges, edges[1:])]
            self.assertEqual(len(set(held)), 1, (step, held))

    def test_few_values_stand_in_the_middle_of_their_bars(self):
        self.assertEqual(self.bars([0, 1, 1, 2, 4] * 20), ([-0.5, 0.5, 1.5, 2.5, 3.5, 4.5], 1.0, [0.0, 1.0, 2.0, 3.0, 4.0]))
        self.assertEqual(self.bars([0, 2, 5] * 30)[1], 1.0)  # the smallest distance is 2, the step is 1

    def test_how_many_bars(self):
        self.assertIsNone(self.bars_or_none(range(5002)))  # 5001 steps: fine enough for the library
        self.assertIsNotNone(self.bars_or_none(range(5001)))
        self.assertLess(len(self.bars([0, 1, 2] * 1000 + [3000])[0]), 92)  # a long tail
        self.assertLessEqual(self.bars(list(range(40, 60)) * 100 + [0, 99])[1], 2)  # Sturges alone would take 10
        edges, width, ticks = self.bars(list(range(31)) * 400)
        self.assertEqual((len(edges), width, ticks), (32, 1.0, [0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0]))

    def test_the_last_value_on_an_edge(self):
        edges = self.bars([v for v in range(101) for _ in range(3)])[0]
        self.assertEqual(edges[-1], 100)  # 100 joins 90 to 99
        edges = self.bars([v % 21 for v in range(400)])[0]
        self.assertGreater(edges[-1], 20)  # among bars of 2 it would be half as much again

    def test_what_is_left_to_the_library(self):
        for vals in ([], [3, 3], [None, 1], [i / 7 for i in range(50)], [1e301, 1.0], [1e-320, 1.0]):
            self.assertIsNone(cw._bars(vals), vals)
        self.assertEqual(len(self.bars([None, 1, 2])[0]), 3)

    def test_the_targets(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text("v\n" + "".join(f"{v}\n" for v in [0, 0, 1, 2, 2, 3, 6] * 9), encoding="utf-8")
            made = {t: run("build", "--chart", "histogram", "--target", t, "--data", str(f), "--x", "v")[1] for t in ("vega-lite", "matplotlib", "observable-plot")}
            x = json.loads(made["vega-lite"][made["vega-lite"].index("{"):])["encoding"]["x"]
            self.assertEqual((x["bin"], x["axis"]["values"][-1]), ({"extent": [-0.5, 6.5], "step": 1.0, "nice": False}, 6))
            self.assertIn("bins=[-0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5]); ax.set_xticks(", made["matplotlib"])
            self.assertIn("thresholds: [-0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5]", made["observable-plot"])
            f.write_text("v\n" + "".join(f"{v}\n" for v in range(101)), encoding="utf-8")
            out = run("build", "--chart", "histogram", "--target", "observable-plot", "--data", str(f), "--x", "v")[1]
            last = json.loads(re.search(r"thresholds: (\[[^]]*\])", out)[1])[-1]
            self.assertTrue(100 < last < 100.1, last)  # Plot leaves out a value on the last edge

    def test_vega_divides(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            vals = [round(1.0265 + i * 0.0001, 4) for i in range(80)] * 5
            f.write_text("v\n" + "".join(f"{v}\n" for v in vals), encoding="utf-8")
            out = run("build", "--chart", "histogram", "--target", "vega-lite", "--data", str(f), "--x", "v")[1]
            b = json.loads(out[out.index("{"):])["encoding"]["x"]["bin"]
            lo, width = b["extent"][0], b["step"]
            counts = {}
            for v in vals:
                k = math.floor((v - lo) / width + 1e-14)
                counts[k] = counts.get(k, 0) + 1
            inner = [counts[k] for k in sorted(counts)][1:-1]
            self.assertEqual(len(set(inner)), 1, counts)

    def test_vega_keeps_the_last_two_bars_apart(self):
        # Vega moves every value past the last bar's start to that start, and (38.05 - 35.35) / 0.1 is a little less than 27
        for vals in ([round(35.4 + i * 0.1, 1) for i in range(28)] * 3, [round(380.9 + i * 0.1, 1) for i in range(23)] * 9, [(210 + i) / 100 for i in range(15)]):
            b = json.loads(cw.build_vega_lite("histogram", [{"v": str(v)} for v in vals], "v", "v", None, "t", "v.csv"))["encoding"]["x"]["bin"]
            (lo, hi), width = b["extent"], b["step"]
            used = {math.floor((min(v, hi - width) - lo) / width + 1e-14) for v in vals}
            self.assertEqual(used, {int((v - lo) / width + 1e-4) for v in vals}, b)


class MissingPeriodTests(unittest.TestCase):
    """A period without a row is left empty, not joined over."""

    def chart(self, text, *more, chart="line", target="chartjs"):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text(text, encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                rc, out = run("build", "--chart", chart, "--target", target, "--data", str(f), "--x", "x", "--y", "v", *more)
        self.assertEqual(rc, 0, out)
        return err.getvalue() + out

    def drawn(self, text, *more, **kw):
        out = self.chart(text, *more, **kw)
        data = json.loads(out[out.index("{\n"):])["data"]
        return data["labels"], [s["data"] for s in data["datasets"]], out

    def rows(self, *xs):
        return "x,v\n" + "".join(f"{x},{i + 1}\n" for i, x in enumerate(xs))

    def test_the_line_breaks(self):
        labels, data, out = self.drawn(self.rows(2005, 2006, 2007, 2008, 2012, 2013, 2014))
        self.assertEqual(labels, [str(y) for y in range(2005, 2015)])
        self.assertEqual(data[0][3:8], [4.0, None, None, None, 5.0])
        self.assertIn("3 periods without a row, the first 2009 to 2011", out)
        self.assertEqual(len(self.drawn(self.rows(2005, 2006, 2007, 2008, 2012, 2013, 2014), "--flag", "joinGaps")[0]), 7)

    def test_months_quarters_weeks_and_games(self):
        for xs, new in ((("2020-01-31", "2020-02-29", "2020-03-31", "2020-05-31", "2020-06-30"), "2020-04-30"),
                        (("2021-10-15", "2021-11-15", "2022-01-15", "2022-02-15", "2022-03-15"), "2021-12-15"),
                        (("2020-Q3", "2020-Q4", "2021-Q1", "2021-Q3", "2021-Q4"), "2021-Q2"), (("2020-10", "2020-11", "2021-01", "2021-02", "2021-03"), "2020-12"),
                        (("2020-01-06", "2020-01-13", "2020-01-20", "2020-02-03", "2020-02-10"), "2020-01-27"), ((1900, 1904, 1908, 1912, 1920), "1916")):
            labels = self.drawn(self.rows(*xs))[0]
            self.assertEqual(sorted(set(labels) - {str(v) for v in xs}), [new])
            self.assertEqual(labels, sorted(labels))

    def test_what_is_left_alone(self):
        days = ["2024-01-04", "2024-01-05", "2024-01-08", "2024-01-09", "2024-01-10", "2024-01-11"]  # a weekend
        for xs in (days, [2020, 2021, 2022], ["a", "b", "c", "d"], [2020, 2021, 2022, 2023], [1950, 1960, 1970, 1980, *range(1981, 1995)], [2001, 2003, 2008, 2009], [2000, 2002, 2004, 2006, 2008, 2009], [2000, 2001, 2002, 2003, 2050]):
            self.assertEqual(self.drawn(self.rows(*xs))[0], [str(v) for v in xs])

    def test_uneven_steps_are_named(self):
        self.assertIn("steps of 'x' are uneven", self.chart(self.rows(1950, 1960, 1970, 1980, *range(1981, 1995))))
        self.assertNotIn("uneven", self.chart(self.rows(1950, 1960, 1970, 1980, *range(1981, 1995)), target="vega-lite"))
        self.assertNotIn("uneven", self.chart(self.rows(2020, 2021, 2022, 2023)))
        text = "x,v,s\n" + "".join(f"{y},1,{'a' if y in (2000, 2001, 2005, 2009) else 'b'}\n" for y in (2000, 2001, 2002, 2003, 2004, 2005, 2008, 2009, 2010, 2011))
        self.assertIn("uneven", self.chart(text, "--series", "s", chart="multi-line"))  # together they have a hole, neither alone is regular

    def test_targets_without_gaps_say_so(self):
        out = self.chart(self.rows(2020, 2021, 2022, 2024, 2025), target="mermaid")
        self.assertIn("joins 2022 and 2024 as if nothing were missing", out)
        self.assertNotIn("2023,", out)

    def test_each_series_has_its_own_holes(self):
        a = [(y, "a") for y in range(2000, 2008)]
        b = [(y, "b") for y in range(1998, 2008) if y != 2003]
        text = "x,v,s\n" + "".join(f"{y},1,{s}\n" for y, s in a + b)
        labels, data, out = self.drawn(text, "--series", "s", chart="multi-line")
        self.assertEqual(labels, [str(y) for y in range(1998, 2008)])  # the table starts with 2000
        self.assertIn("not in order of time", out)
        self.assertEqual([d[5] for d in data].count(None), 1)
        spec = self.chart(text, "--series", "s", chart="multi-line", target="vega-lite")
        self.assertIn({"x": "2003", "v": None, "s": "b"}, json.loads(spec[spec.index("{\n"):])["data"]["values"])

    def test_the_empty_rows_stand_in_order(self):
        text = "x,v,s\n" + "".join(f"{y},{y - 1990},{s}\n" for y in range(2000, 2012) for s in "abc" if not (s == "b" and 2003 <= y <= 2005 or y in (2008, 2009)))
        for more, years in (((), range(2000, 2012)), (("--flag", "keepOrder"), range(2011, 1999, -1))):
            body = text if not more else "x,v,s\n" + "\n".join(sorted(text.split("\n")[1:-1], key=lambda t: (-int(t[:4]), t))) + "\n"
            labels, data, _ = self.drawn(body, "--series", "s", *more, chart="multi-line")
            self.assertEqual(labels, [str(y) for y in years])
            self.assertEqual([[y for y, v in zip(labels, d) if v is None] for d in data],
                             [[str(y) for y in years if y in (2008, 2009) or name == "b" and 2003 <= y <= 2005] for name in "abc"])

    def test_where_no_row_is_added(self):
        far = self.chart(self.rows(2000, 2001, 2002, 2003, 2050))  # 46 empty years for 5 with a value
        self.assertIn("46 periods without a row", far)
        self.assertNotIn("--target vega-lite", far)
        gap = self.rows(2020, 2021, 2022, 2024, 2025)
        self.assertNotIn("without a row", self.chart(gap, "--flag", "joinGaps"))
        out = self.chart(gap, "--flag", "dataByUrl", target="vega-lite")  # the chart reads the file itself
        self.assertIn("joins 2022 and 2024", out)
        out = self.chart(gap, "--series", "x", chart="stacked-area", target="vega-lite")
        self.assertIn("joins 2022 and 2024", out)
        self.assertNotIn('"2023"', out)
        self.assertEqual(len(self.drawn(self.rows("2021-01-30", "2021-03-30", "2021-04-30", "2021-05-30", "2021-06-30"))[0]), 5)  # no 30th of February

    def test_a_hole_in_only_some_series(self):
        text = "x,v,s\n" + "".join(f"{y},1,{s}\n" for s in "ab" for y in range(2000, 2008) if s == "a" or y != 2003)
        self.assertNotIn("without a row", self.chart(text, "--series", "s", chart="stacked-bar"))
        self.assertIn("(b)", self.chart(text, "--series", "s", chart="multi-line"))

    def test_order_of_time(self):
        self.assertEqual(self.drawn(self.rows("2021-03", "2021-01", "2021-02"))[:2], (["2021-01", "2021-02", "2021-03"], [[2.0, 3.0, 1.0]]))
        self.assertEqual(self.drawn(self.rows("31/12/2020", "1/11/2020"))[0], ["1/11/2020", "31/12/2020"])
        newest = self.rows(2025, 2024, 2022, 2021, 2020)
        self.assertEqual(self.drawn(newest)[0], [str(y) for y in range(2020, 2026)])
        self.assertEqual(self.drawn(newest, "--flag", "keepOrder")[0], [str(y) for y in range(2025, 2019, -1)])
        self.assertEqual(self.drawn("x,v\n2020,9\n2012,8\n2015,3\n", chart="column")[0], ["2020", "2012", "2015"])  # ranked by value

    def test_the_data_report_names_them(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text(self.rows(2005, 2006, 2007, 2008, 2012, 2013, 2014), encoding="utf-8")
            self.assertIn("no row for 2009, 2010, 2011", run("data", str(f))[1])
            f.write_text(self.rows(2005, 2006, 2007, 2008, 2009), encoding="utf-8")
            self.assertNotIn("missing-periods", run("data", str(f))[1])


class MixedScatterTests(unittest.TestCase):
    """A scatter plot whose series were drawn one over the other showed whichever came last in the file."""
    ROWS = [(i % 40, i * 7 % 40, "ann" if i < 200 else "bob") for i in range(400)]

    def chart(self, target, *more, rows=ROWS):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text("x,v,s\n" + "".join(f"{a},{b},{s}\n" for a, b, s in rows), encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                rc, out = run("build", "--chart", "scatter", "--target", target, "--data", str(f), "--x", "x", "--y", "v", *(more or ("--series", "s")))
        self.assertEqual(rc, 0, err.getvalue())
        return out, err.getvalue()

    def taken_in_turns(self, order):
        """Neither half of the drawing belongs to one series."""
        half = order[len(order) // 2:]
        self.assertEqual(len(order), 400)
        self.assertTrue(0.35 < half.count("bob") / len(half) < 0.65, half.count("bob") / len(half))

    def test_vega_lite(self):
        out, _ = self.chart("vega-lite")
        rows = json.loads(out)["data"]["values"]
        self.taken_in_turns([r["s"] for r in rows])
        self.assertEqual(sorted((r["x"], r["v"], r["s"]) for r in rows), sorted(self.ROWS))
        self.assertEqual(out, self.chart("vega-lite")[0])  # the same on every run

    def test_plotly_keeps_one_legend_entry(self):
        traces = json.loads(self.chart("plotly")[0])["data"]
        self.taken_in_turns([t["name"] for t in traces for _ in t["x"]])
        self.assertEqual([t["name"] for t in traces if t["showlegend"]], ["ann", "bob"])
        self.assertEqual({(t["name"], t["legendgroup"], t["marker"]["color"]) for t in traces}, {("ann", "ann", "#1f77b4"), ("bob", "bob", "#ff7f0e")})
        self.assertEqual(sorted((float(a), b, t["name"]) for t in traces for a, b in zip(t["x"], t["y"])), sorted(self.ROWS))

    def test_echarts(self):
        opt = json.loads(self.chart("echarts")[0])
        self.taken_in_turns([t["name"] for t in opt["series"] for _ in t["data"]])
        self.assertEqual([t["name"] for t in opt["series"][:4]], ["ann", "bob", "bob", "ann"])  # there and back, so no series is always the later one
        self.assertTrue(opt["xAxis"]["scale"] and opt["yAxis"]["scale"])  # years from 0 on are one stripe

    def test_observable_plot(self):
        out, _ = self.chart("observable-plot")
        self.taken_in_turns(re.findall(r'"s": "(\w+)"', out))

    def test_matplotlib(self):
        out, _ = self.chart("matplotlib")
        self.taken_in_turns([{"C0": "ann", "C1": "bob"}[c] for c in re.findall(r"'(C\d)'", out.split("c=[")[1])])
        self.assertIn("ax.scatter([], [], color='C1', label='bob')", out)

    def test_a_note_where_the_target_cannot(self):
        for target in ("chartjs", "quickchart", "xlsx", "pptx", "gsheets"):
            self.assertIn("points of 'ann' lie under a series", self.chart(target)[1], target)
        apart = [(a, b + (100 if s == "bob" else 0), s) for a, b, s in self.ROWS]
        self.assertNotIn("lie under", self.chart("chartjs", rows=apart)[1])
        self.assertNotIn("lie under", self.chart("vega-lite")[1])

    def test_one_series_and_no_series(self):
        one = [(a, b, "ann") for a, b, _ in self.ROWS[:20]]
        for target in ("vega-lite", "plotly", "echarts", "observable-plot", "matplotlib", "chartjs"):
            self.chart(target, rows=one)
            self.chart(target, "--title", "t", rows=one)
        self.assertEqual(len(json.loads(self.chart("plotly", rows=one)[0])["data"]), 1)

    def test_focus_lies_on_top(self):
        rows = json.loads(self.chart("vega-lite", "--series", "s", "--focus", "ann")[0])["data"]["values"]
        self.assertEqual({r["s"] for r in rows[-200:]}, {"ann"})
        out, _ = self.chart("matplotlib", "--series", "s", "--focus", "ann")
        self.assertIn("zorder=3", out)
        self.assertNotIn("c=[", out)
        self.assertNotIn("lie under", self.chart("chartjs", "--series", "s", "--focus", "ann")[1])

    def test_many_points_in_one_place(self):
        rows = [(i % 5, i % 4, "ab"[i % 2]) for i in range(100)]
        for more in ((), ("--series", "s"), ("--title", "t")):
            self.assertIn("100 points stand in about 20 places", self.chart("vega-lite", *more, rows=rows)[1])
        self.assertNotIn("places", self.chart("vega-lite", rows=[(i % 2, i % 4, "a") for i in range(99)])[1])  # too few to matter
        self.assertNotIn("places", self.chart("vega-lite", rows=[(i % 7, i % 3, "a") for i in range(100)])[1])  # 21 places

    def test_days_keep_their_order(self):
        """The points change places, and with them went the order of the axis: Mon, Wed, Tue."""
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        rows = [(d, i, s) for s in ("ann", "bob") for i, d in enumerate(days * 4)]
        for more in (("--series", "s"), ("--series", "s", "--focus", "ann")):
            self.assertEqual(json.loads(self.chart("vega-lite", *more, rows=rows)[0])["encoding"]["x"]["sort"], days)
        axis = json.loads(self.chart("plotly", rows=rows)[0])["layout"]["xaxis"]
        self.assertEqual((axis["type"], axis["categoryorder"], axis["categoryarray"]), ("category", "array", days))
        self.assertNotIn("categoryarray", json.loads(self.chart("plotly")[0])["layout"]["xaxis"])

    def test_a_row_without_x(self):
        """One "NA" made a category of every number."""
        rows = [("NA", 5, "ann"), ("", 6, "bob"), *self.ROWS[:20], *self.ROWS[-20:]]
        out, err = self.chart("vega-lite", rows=rows)
        self.assertEqual(json.loads(out)["encoding"]["x"]["type"], "quantitative")
        self.assertIn("2 of 42 rows have no value in 'x'", err)
        for target in ("plotly", "echarts", "observable-plot", "matplotlib", "chartjs"):
            self.assertNotIn("NA", self.chart(target, rows=rows)[0], target)
        out, _ = self.chart("vega-lite", rows=[("", 1, "ann"), ("2020-01-01", 2, "ann"), ("2020-02-01", 3, "bob")])
        self.assertEqual(json.loads(out)["encoding"]["x"]["type"], "temporal")
        names = [("NA", 1, "ann"), ("Kenya", 2, "bob"), ("Chad", 3, "ann")]  # among names it may be Namibia
        out, err = self.chart("vega-lite", rows=names)
        self.assertEqual((len(json.loads(out)["data"]["values"]), err), (3, ""))

    def test_a_note_for_an_empty_chart(self):
        rows = [("Kenya", 2, "bob"), ("Chad", 3, "ann")]
        for target in ("echarts", "matplotlib", "chartjs", "xlsx"):
            self.assertIn("this chart is empty", self.chart(target, rows=rows)[1], target)
        for target in ("vega-lite", "plotly", "observable-plot"):
            self.assertEqual(self.chart(target, rows=rows)[1], "")

    def test_a_series_without_a_name(self):
        traces = json.loads(self.chart("plotly", rows=[(a, b, "" if s == "ann" else s) for a, b, s in self.ROWS])[0])["data"]
        self.assertEqual({(t["name"], t["legendgroup"]) for t in traces}, {("(blank)", "(blank)"), ("bob", "bob")})  # without a group the parts would answer a click one by one


class GroupedOverTimeTests(unittest.TestCase):
    """Vega-Lite ignores an offset on a time scale: grouped bars over years were drawn as one stack."""

    def spec(self, text, *more):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text(text, encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                rc, out = run("build", "--chart", "grouped-bar", "--target", "vega-lite", "--data", str(f), "--x", "x", "--y", "v", "--series", "s.t", *more)
        self.assertEqual(rc, 0, err.getvalue())
        return json.loads(out[out.index("{\n"):]), err.getvalue()

    def test_a_place_for_each_period(self):
        spec, _ = self.spec("x,s.t,v\n2020,a,1\n2020,b,2\n2021,a,3\n2021,b,4\n")
        self.assertEqual(spec["encoding"]["x"], {"field": "x", "type": "ordinal", "sort": None, "scale": {"domain": ["2020", "2021"]}, "axis": {"labelExpr": "utcFormat(toDate(datum.value), '%Y')"}})
        self.assertEqual(spec["encoding"]["xOffset"]["title"], "s.t")  # not s\\.t, as the escaped field would have it
        self.assertEqual([f["code"] for f in cw.lint_book_rules(spec) + cw.lint_vega_lite(spec) if f["code"] in ("offset-on-scale", "uneven-time")], [])

    def test_a_file_read_by_the_browser(self):
        spec, _ = self.spec("x,s.t,v\n2020,a,1\n2020,b,2\n2021,a,3\n2021,b,4\n", "--flag", "dataByUrl")
        self.assertEqual(spec["data"]["format"], {"type": "csv", "parse": {"x": "string"}})

    def test_lint_names_the_stack(self):
        spec, _ = self.spec("x,s.t,v\n2020,a,1\n2020,b,2\n2021,a,3\n2021,b,4\n")
        spec["encoding"]["x"] = {"field": "x", "type": "temporal"}
        self.assertIn("offset-on-scale", [f["code"] for f in cw.lint_book_rules(spec)])

    def test_an_empty_period_keeps_its_place(self):
        spec, _ = self.spec("x,s.t,v\n" + "".join(f"{y},{s},1\n" for y in (2015, 2016, 2017, 2018, 2021) for s in "ab"))
        self.assertEqual(spec["encoding"]["x"]["scale"]["domain"], [str(y) for y in range(2015, 2022)])

    def test_uneven_years(self):
        text = "x,s.t,v\n" + "".join(f"{y},{s},1\n" for y in (2015, 2016, 2021, 2034) for s in "ab")
        spec, said = self.spec(text)
        self.assertIn("--chart multi-line draws them to scale", said)
        self.assertIn("groups of bars need this axis", next(f["message"] for f in cw.lint_vega_lite(spec) if f["code"] == "uneven-time"))


class FocusTests(unittest.TestCase):
    """--focus: the series the chart is about in colour, the others in one grey."""
    LONG = "x,s,v\n" + "".join(f"{y},{s},{i + y % 3}\n" for i, s in enumerate(("Ann", "Bob", "Cy, Inc", "Dee")) for y in (2020, 2021, 2022))
    LONG = LONG.replace("Cy, Inc", '"Cy, Inc"')

    def chart(self, *more, text=LONG, chart="multi-line", target="vega-lite", series=("--series", "s"), rc=0):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text(text, encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                got, out = run("build", "--chart", chart, "--target", target, "--data", str(f), "--x", "x", "--y", "v", *series, *more)
        self.assertEqual(got, rc, out + err.getvalue())
        return (json.loads(out[out.index("{\n"):]) if rc == 0 and target in ("vega-lite", "chartjs") else out + err.getvalue())

    def colours(self, spec, by="color"):
        sc = spec["encoding"][by]["scale"]
        return dict(zip(sc["domain"], sc["range"]))

    def test_one_series_in_colour(self):
        spec = self.chart("--focus", "bob")
        self.assertEqual(self.colours(spec), {"Ann": cw.REST_COLOUR, "Bob": cw.FOCUS_COLOURS[0], "Cy, Inc": cw.REST_COLOUR, "Dee": cw.REST_COLOUR})
        self.assertEqual(spec["encoding"]["strokeWidth"], {"condition": {"test": 'datum["s"] === "Bob"', "value": 3}, "value": 1.25})
        rows = spec["data"]["values"]
        self.assertEqual([r["s"] for r in rows[-3:]], ["Bob"] * 3)  # drawn last, so on top
        self.assertEqual(len(rows), 12)
        legend = spec["encoding"]["color"]["legend"]
        self.assertEqual(legend["values"], ["Bob", "Ann"])
        self.assertIn("other s (3)", legend["labelExpr"])

    def test_two_names_and_a_name_with_a_comma(self):
        got = self.colours(self.chart("--focus", "Dee,Ann"))
        self.assertEqual((got["Dee"], got["Ann"], got["Bob"]), (*cw.FOCUS_COLOURS, cw.REST_COLOUR))
        self.assertEqual(self.colours(self.chart("--focus", "Cy, Inc"))["Cy, Inc"], cw.FOCUS_COLOURS[0])

    def test_names_that_do_not_fit(self):
        for name, says in (("Eve", "not in 's'"), ("", "not in 's'"), ("Bob,Eve", "Eve"), ("Ann,Bob,Dee", "one name or two")):
            self.assertIn(says, self.chart("--focus", name, rc=1), name)
        self.assertIn("names everything", self.chart("--focus", "a,b", text="x,s,v\n1,a,1\n1,b,2\n2,a,3\n2,b,1\n", rc=1))
        self.assertIn("--series", self.chart("--focus", "2020", series=(), chart="line", rc=1))
        self.assertIn("it knows", self.chart("--focus", "Bob", chart="heatmap", rc=1))
        self.assertIn("inline data", self.chart("--focus", "Bob", "--flag", "dataByUrl", rc=1))

    def test_numbers_as_names(self):
        spec = self.chart("--focus", "6", text="x,s,v\n1,4,1\n2,4,2\n1,6,3\n2,6,1\n1,8,2\n2,8,2\n")
        self.assertEqual(self.colours(spec), {4.0: cw.REST_COLOUR, 6.0: cw.FOCUS_COLOURS[0], 8.0: cw.REST_COLOUR})
        self.assertIn('datum["s"] === 6.0', spec["encoding"]["strokeWidth"]["condition"]["test"])

    def test_one_and_one_point_nought(self):
        spec = self.chart("--focus", "1", text="x,s,v\n1,1,1\n1,1.0,2\n1,2,3\n2,2,1\n", chart="scatter")  # one number for Vega-Lite
        self.assertEqual(self.colours(spec), {1.0: cw.FOCUS_COLOURS[0], 2.0: cw.REST_COLOUR})

    def test_a_name_that_fits_twice(self):
        text = "x,s,v\n1,US,1\n1,us,2\n1,uk,3\n"
        self.assertIn("has US and us", self.chart("--focus", "Us", text=text, rc=1))
        self.assertEqual(self.colours(self.chart("--focus", "us", text=text))["us"], cw.FOCUS_COLOURS[0])

    def test_a_name_without_a_number(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "v.csv"
            f.write_text("x,s,v\n1,a,\n2,a,\n1,b,1\n2,b,2\n", encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                got, _ = run("build", "--chart", "line", "--target", "vega-lite", "--data", str(f), "--x", "x", "--y", "v", "--series", "s", "--focus", "a")
        self.assertEqual(got, 0)
        self.assertIn("no number in 'v'", err.getvalue())

    def test_a_bar_with_a_series_is_a_stack(self):
        spec = self.chart("--focus", "Dee", chart="bar")
        self.assertEqual(spec["mark"]["stroke"], "white")
        self.assertEqual(spec["encoding"]["order"]["field"], "_rest")
        self.assertNotIn("order", self.chart("--focus", "Dee", chart="grouped-bar")["encoding"])

    def test_the_axis_keeps_its_order(self):
        text = "x,s,v\nQ3,a,1\nQ1,a,2\nQ1,b,3\nQ2,b,4\n"
        self.assertEqual(self.chart("--focus", "a", text=text)["encoding"]["x"]["sort"], ["Q3", "Q1", "Q2"])
        long = "x,s,v\n" + "".join(f"n{i},{'ab'[i % 2]},{i}\n" for i in range(600))
        spec = self.chart("--focus", "a", text=long)
        self.assertIsNone(spec["encoding"]["x"]["sort"])  # Vega fails on a list of thousands
        self.assertEqual([r["s"] for r in spec["data"]["values"][:3]], ["a", "b", "a"])

    def test_a_bar(self):
        text = "x,v\nnorth,3\nsouth,5\nwest,2\n"
        spec = self.chart("--focus", "West", text=text, chart="bar", series=())
        self.assertEqual(self.colours(spec)["west"], cw.FOCUS_COLOURS[0])
        self.assertIsNone(spec["encoding"]["color"]["legend"])
        self.assertEqual([f["code"] for f in cw.lint_round7(spec) if f["code"] == "adjacent-contrast"], [])  # the bars stand apart
        spec = self.chart("--focus", "3", text="x,v\n1,3\n2,5\n3,2\n", chart="bar", series=())
        self.assertEqual([f["code"] for f in cw.lint_round7(spec) if f["code"] == "adjacent-contrast"], [])
        self.assertEqual(self.chart("--focus", "West", text=text, chart="bar", series=(), target="chartjs")["data"]["datasets"][0]["backgroundColor"],
                         [cw.REST_COLOUR, cw.REST_COLOUR, cw.FOCUS_COLOURS[0]])
        self.assertIn(f"color=['{cw.REST_COLOUR}', '{cw.REST_COLOUR}', '{cw.FOCUS_COLOURS[0]}']", self.chart("--focus", "west", text=text, chart="bar", series=(), target="matplotlib"))

    def test_a_bar_for_a_missing_year(self):
        text = "x,v\n2018,3\n2019,4\n2020,5\n2022,6\n2023,7\n"
        spec = self.chart("--focus", "2022", text=text, chart="column", series=())
        self.assertEqual([y for y, c in self.colours(spec).items() if c != cw.REST_COLOUR], ["2022"])
        self.assertEqual(spec["encoding"]["color"]["field"], "_label")  # Vega reads the x column as dates, which match no text
        self.assertEqual([f["code"] for f in cw.lint_round7(spec) if f["code"] == "adjacent-contrast"], [])
        self.assertEqual([r["_label"] for r in spec["data"]["values"]], ["2018", "2019", "2020", "2021", "2022", "2023"])

    def test_a_stack_starts_with_the_focus(self):
        spec = self.chart("--focus", "Dee", chart="stacked-bar")
        self.assertEqual(spec["transform"], [{"calculate": 'datum["s"] === "Dee" ? 0 : 1', "as": "_rest"}])
        self.assertEqual(spec["encoding"]["order"]["field"], "_rest")
        self.assertEqual(spec["mark"]["stroke"], "white")
        stack = self.chart("--focus", "Dee", chart="stacked-bar", target="chartjs")["data"]["datasets"]
        self.assertEqual([(s["label"], s["borderColor"]) for s in stack], [(n, "#ffffff") for n in ("Dee", "Ann", "Bob", "Cy, Inc")])

    def test_one_other_keeps_its_name(self):
        spec = self.chart("--focus", "a", text="x,s,v\n1,a,1\n1,b,2\n2,a,3\n2,b,1\n")
        self.assertEqual(spec["encoding"]["color"]["legend"]["labelExpr"], 'datum.value === "b" ? "b" : datum.label')

    def test_lint_still_sees_a_stack(self):
        spec = self.chart("--focus", "Dee", chart="stacked-bar")
        spec["mark"] = "bar"  # no white edge
        self.assertEqual([f["code"] for f in cw.lint_round7(spec) if f["code"] == "adjacent-contrast"], ["adjacent-contrast"])

    def test_the_points_on_top(self):
        self.assertEqual(self.chart("--focus", "Ann", chart="scatter")["data"]["values"][-1]["s"], "Ann")
        got = self.chart("--focus", "Ann", chart="scatter", target="chartjs")["data"]["datasets"]
        self.assertEqual([(s["label"], s["order"]) for s in got], [("Ann", 0), ("Bob", 1), ("Cy, Inc", 1), ("Dee", 1)])

    def test_other_targets(self):
        lines = self.chart("--focus", "Bob", target="chartjs")["data"]["datasets"]
        self.assertEqual([(s["borderColor"], s["borderWidth"]) for s in lines], [(cw.FOCUS_COLOURS[0], 3) if s["label"] == "Bob" else (cw.REST_COLOUR, 1.25) for s in lines])
        code = self.chart("--focus", "Bob", target="matplotlib")
        self.assertEqual((code.count(repr(cw.REST_COLOUR)), code.count(repr(cw.FOCUS_COLOURS[0])), code.count("label=")), (3, 1, 2))
        self.assertIn("other s (3)", code)
        self.assertIn("zorder=3", code)
        self.assertEqual((code.count("marker='o'"), code.count("marker='.'")), (1, 3))
        self.assertIn("--focus left out", self.chart("--focus", "Bob", target="mermaid"))
        self.assertNotIn("color", self.chart(target="matplotlib"))  # and nothing changes without it

    def test_the_colours_hold(self):
        rgbs = [cw._hex_rgb(c) for c in (*cw.FOCUS_COLOURS, cw.REST_COLOUR)]
        self.assertEqual(cw._merged_pairs(rgbs), [])
        self.assertTrue(all(cw._contrast(c, (1, 1, 1) if max(rgbs[0]) <= 1 else (255, 255, 255)) >= 3 for c in rgbs))
        ls = sorted(cw._lstar(c) for c in rgbs)
        self.assertTrue(all(b - a >= 10 for a, b in zip(ls, ls[1:])), ls)

    def test_lint_counts_one_grey_once(self):
        names = [f"n{i}" for i in range(14)]
        spec = {"mark": "line", "data": {"values": [{"x": x, "s": s, "v": x} for s in names for x in (1, 2, 3)]},
                "encoding": {"x": {"field": "x", "type": "quantitative"}, "y": {"field": "v", "type": "quantitative"},
                             "color": {"field": "s", "type": "nominal", "scale": {"domain": names, "range": ["#175b8c"] + ["#949494"] * 13}}}}
        codes = lambda: {f["code"] for f in cw.lint_vega_lite(spec)}
        self.assertFalse(codes() & {"colour-budget", "grey-collapse"})
        spec["encoding"]["color"]["scale"]["range"] = ["#175b8c", "#949494"]  # too short: the colours come round again
        self.assertIn("colour-budget", codes())


class VegaNameTests(unittest.TestCase):
    """Vega-Lite takes the dot of Sepal.Length for a path into the row; unescaped, the chart is empty."""

    def fields(self, node):
        if isinstance(node, list):
            return [f for n in node for f in self.fields(n)]
        if not isinstance(node, dict):
            return []
        return [v for k, v in node.items() if k == "field"] + [f for k, v in node.items() if k != "data" for f in self.fields(v)]

    def test_every_chart_escapes_its_columns(self):
        rows = [{"a.b": str(i), "c[0]": str(5 - i), "e'f": g} for i in (1, 2, 3) for g in ("p", "q")]
        for chart in ("histogram", "bar", "line", "scatter", "slope", "bump", "waterfall", "diverging-bar", "grouped-bar", "heatmap", "dumbbell", "small-multiples"):
            spec = json.loads(cw.build_vega_lite(chart, [dict(r) for r in rows], "a.b", "c[0]", "e'f", None, "d.csv"))
            used = {f for f in self.fields(spec) if isinstance(f, str)}
            self.assertFalse(used & {"a.b", "c[0]", "e'f"}, (chart, used))
            self.assertTrue(used & {"a\\.b", "c\\[0\\]"}, (chart, used))
            self.assertIn("a.b", spec["data"]["values"][0], chart)  # the rows keep their names

    def test_plain_names_stay(self):
        spec = json.loads(cw.build_vega_lite("bar", [{"x col": "a", "y (n)": "3"}], "x col", "y (n)", None, None, "d.csv"))
        self.assertEqual(set(self.fields(spec)), {"x col", "y (n)"})

    def test_diverging_bars_stay_sorted(self):
        rows = [{"n": n, "v.x": v} for n, v in (("p", "3"), ("q", "-2"), ("r", "5"))]
        spec = json.loads(cw.build_vega_lite("diverging-bar", rows, "n", "v.x", None, None, "d.csv"))
        self.assertEqual(spec["encoding"]["y"]["sort"], ["r", "p", "q"])  # Vega-Lite loses "-x" with an escaped name


class RatesDoNotAddUp(unittest.TestCase):
    """Rows of one category are added up; for a rate that is wrong, and the average of averages is too."""
    DATA = "region,county,birth_rate,pop,share\nN,a,10,1000,30\nN,b,50,10,20\nS,c,20,500,10\nS,d,30,500,40\n"

    def build(self, text, *more, y="birth_rate", x="region", chart="bar", target="vega-lite"):
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "d.csv"; p.write_text(text, encoding="utf-8")
            with redirect_stderr(err):
                rc, out = run("build", "--chart", chart, "--target", target, "--data", str(p), "--x", x, "--y", y, *more)
        return rc, out, err.getvalue()

    def values(self, *a, **k):
        y = k.get("y", "birth_rate")
        return {r["region"]: float(r[y]) if r[y] not in ("", None) else None for r in json.loads(self.build(*a, **k)[1])["data"]["values"]}

    def test_a_rate_is_not_added_up_unasked(self):
        for target in ("vega-lite", "terminal", "mermaid", "echarts"):
            rc, out, err = self.build(self.DATA, target=target)
            self.assertEqual(rc, 1); self.assertIn("4 rows make 2 values", out); self.assertIn("--weight", out)
        self.assertEqual(self.build("region,part,rate\nN,a,10%\nN,b,20%\n", y="rate")[0], 1)
        self.assertEqual(self.build("region,part,won\nN,a,10%\nN,b,20%\n", y="won")[0], 1)

    def test_what_may_be_added_up(self):
        self.assertEqual(self.values(self.DATA, "--agg", "sum"), {"N": 60, "S": 50})
        self.assertEqual(self.values(self.DATA, y="share"), {"N": 50, "S": 50})                      # parts of 100
        self.assertEqual(self.build(self.DATA, y="share", x="county")[0], 0)
        each = "region,share\nN,0.6\nN,0.4\nS,0.3\nS,0.7\n"; self.assertEqual(self.values(each, y="share"), {"N": 1, "S": 1})
        years = "region,year,part,share\n" + "".join(f"{r},{t},{k},25\n" for t in (2020, 2021, 2022) for r in "NS" for k in "ab")
        self.assertEqual(self.build(years, "--series", "year", y="share", chart="grouped-bar")[0], 0)  # each year is one whole
        self.assertEqual(self.build(years, y="share")[0], 1)
        self.assertEqual(self.build("region,home,showers_per_week\nN,a,3\nN,b,4\n", y="showers_per_week")[0], 0)
        for name in ("deaths per 100,000", "gdp_per_capita", "homes per sq km"):
            self.assertEqual(self.build(f'region,part,"{name}"\nN,a,3\nN,b,4\n', y=name)[0], 1, name)
        rc, _, err = self.build("region,part,fee (per unit)\nN,a,3\nN,b,4\n", y="fee (per unit)"); self.assertEqual(rc, 0); self.assertIn("is a sum meant", err)
        self.assertEqual(self.build(self.DATA, "--series", "county")[0], 0)                          # nothing to combine
        self.assertEqual(self.build("region,share\nN,60\nN,40\nS,30\nS,40\n", y="share")[0], 1)
        self.assertEqual(self.build("region,share\nN,-60\nN,160\n", y="share")[0], 1)
        self.assertEqual(self.build(self.DATA, chart="strip")[0], 0)

    def test_weight(self):
        rc, out, err = self.build(self.DATA, "--weight", "pop"); self.assertIn("each the average weighted by 'pop'", err)
        got = self.values(self.DATA, "--weight", "pop"); self.assertAlmostEqual(got["N"], 10500 / 1010, 3); self.assertEqual(got["S"], 25)
        rc, out, err = self.build("region,birth_rate,pop\nN,10,1\nN,,5\nN,30,\nS,7,0\nM,8,2\n", "--weight", "pop")
        self.assertEqual({r["region"]: r["birth_rate"] for r in json.loads(out)["data"]["values"]}, {"N": 10, "S": None, "M": 8}); self.assertIn("2 cells without a value or a weight", err)

    def test_weight_reads_money_and_percent_and_huge_numbers(self):
        for w in (("$5", "$15"), ("10%", "30%"), ("1,000", "3,000"), ("5e307", "1.5e308")):
            got = self.values(f'region,birth_rate,pop\nN,1,"{w[0]}"\nN,3,"{w[1]}"\n', "--weight", "pop"); self.assertAlmostEqual(got["N"], 2.5, 3)

    def test_weight_without_one_usable_number_is_no_empty_chart(self):
        for w in ("x", "0", ""):
            self.assertIn("no row has both", self.build(f"region,birth_rate,pop\nN,1,{w}\nN,3,{w}\n", "--weight", "pop")[1])

    def test_weight_leaves_out_columns_it_did_not_combine(self):
        rows = json.loads(self.build(self.DATA, "--weight", "pop")[1])["data"]["values"]; self.assertEqual({c for r in rows for c in r}, {"region", "birth_rate"})

    def test_percent_sign_in_the_name_is_a_rate(self):
        for name in ("Unemployed (%)", "75th percentile"):
            self.assertIn("is a rate", self.build(f"region,{name},pop\nN,10,1\nN,20,2\nS,5,1\n", y=name)[1])

    def test_weight_takes_the_second_measure_along(self):
        text = "region,rate,goal,pop\nN,10,20,1\nN,30,60,3\n"
        rows = json.loads(self.build(text, "--weight", "pop", "--y2", "goal", y="rate", chart="bullet")[1])["data"]["values"]
        self.assertEqual([(float(r["rate"]), float(r["goal"])) for r in rows], [(25, 50)])

    def test_weight_in_a_table_keeps_the_unit(self):
        rc, out, _ = self.build("region,rate,price,pop\nN,10%,$1.50,1\nN,20%,$2.50,3\nS,5%,$4.00,1\n", "--weight", "pop", y="rate,price", chart="table", target="markdown")
        self.assertIn("| N | 17.5% | $2.250 |", out); self.assertIn("| S | 5.0% | $4.000 |", out)

    def test_weight_refusals(self):
        for more in (("--agg", "mean"), ("--flag", "dataByUrl")):
            self.assertIn("does not go with", self.build(self.DATA, "--weight", "pop", *more)[1])
        self.assertIn("does not go with", self.build(self.DATA, "--weight", "pop", chart="scatter", x="pop")[1])
        self.assertIn("negative", self.build(self.DATA.replace(",500,10", ",-5,10"), "--weight", "pop")[1])
        self.assertIn("more than one unit", self.build("region,rate,pop\nN,10%,1\nN,20,3\n", "--weight", "pop", y="rate")[1])
        self.assertIn("'nope' not in", self.build(self.DATA, "--weight", "nope")[1])

    def test_a_stock_and_a_level_get_a_note(self):
        stock = "region,year,population\nN,2020,10\nN,2021,11\nS,2020,9\nS,2021,9\n"
        rc, out, err = self.build(stock, y="population"); self.assertEqual(rc, 0); self.assertIn("added up over the values of 'year'", err)
        self.assertNotIn("added up over", self.build(stock, "--series", "year", y="population", chart="grouped-bar")[2])
        self.assertNotIn("added up over", self.build(stock.replace("2021", "2020"), y="population")[2])
        self.assertIn("is a sum meant", self.build("region,age\nN,10\nN,30\n", y="age")[2])
        self.assertNotIn("is a sum meant", self.build("region,cases age under 5\nN,10\nN,30\n", y="cases age under 5")[2])


class LintOddJson(unittest.TestCase):
    """cw.py lint on JSON that is no chart, or a chart with parts of the wrong shape."""

    GOOD = {"mark": "bar", "title": "t", "data": {"values": [{"a": "x", "b": 1}]}, "encoding": {"x": {"field": "a", "type": "nominal"}, "y": {"field": "b", "type": "quantitative"}}}

    def lint(self, doc, *extra, raw=None):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x.json"
            p.write_bytes(raw if raw is not None else json.dumps(doc).encode())
            out = io.StringIO()
            with redirect_stdout(out):
                code = cw.main(["lint", str(p), "--json", "--strict", *extra])
            return code, [(f["code"], f["message"]) for f in json.loads(out.getvalue())["findings"]] if code != 2 else out.getvalue()

    def test_no_chart_is_a_finding_and_not_clean(self):
        for doc in (3, "bar", None, True, [], [1, "x"], {}, {"name": "package"}, {"layer": []}, {"kind": "Pod", "spec": {"containers": [1]}}, {"spec": {"spec": {}}}):
            with self.subTest(doc=doc):
                code, found = self.lint(doc)
                self.assertEqual((code, [c for c, _ in found]), (1, ["not-a-spec"]), found)

    def test_a_list_of_charts_is_checked_one_by_one(self):
        bad = json.loads(json.dumps(self.GOOD))
        bad["encoding"]["y"]["scale"] = {"domain": [5, 11]}
        bad["data"]["values"] = [{"a": "x", "b": 10}, {"a": "y", "b": 11}]
        code, found = self.lint([self.GOOD, bad, 7])
        codes = [c for c, _ in found]
        self.assertEqual(code, 1)
        self.assertEqual([c for c in codes if c in ("list-of-specs", "lie-factor", "not-a-spec")], ["list-of-specs", "not-a-spec", "lie-factor"])

    def test_a_part_of_the_wrong_shape_is_named_and_the_rest_checked(self):
        for path, value, name in ((("encoding",), ["x"], "encoding is a list of 1"), (("encoding", "x"), 3, "encoding.x is the number 3"),
                                  (("encoding", "x", "field"), ["a"], "encoding.x.field is a list"), (("encoding", "y", "scale"), "log", "encoding.y.scale is the text 'log'"),
                                  (("encoding", "tooltip"), ["a"], "encoding.tooltip entry 0 is the text 'a'"), (("data",), True, "data is true"),
                                  (("data", "values"), 5, "data.values is the number 5"), (("mark",), ["bar"], "mark is a list"), (("config",), [], "config is a list of 0"),
                                  (("encoding", "x"), [{"field": "a"}], "encoding.x is a list of 1"), (("encoding", "x", "type"), 5, "encoding.x.type is the number 5"),
                                  (("encoding", "x", "axis"), "none", "encoding.x.axis is the text 'none'"), (("encoding", "x", "scale"), {"range": 5}, "encoding.x.scale.range is the number 5"),
                                  (("encoding", "x", "scale"), {"type": ["log"]}, "encoding.x.scale.type is a list"), (("mark",), {"type": 5}, "mark.type is the number 5"),
                                  (("resolve",), 5, "resolve is the number 5"), (("resolve",), {"scale": 5}, "resolve.scale is the number 5"),
                                  (("facet",), True, "facet is true"), (("facet",), {"row": "a"}, "facet.row is the text 'a'"), (("facet",), {"field": [1]}, "facet.field is a list of 1"),
                                  (("config",), {"axis": True}, "config.axis is true"), (("config",), {"axis": {"gridWidth": "2"}}, "config.axis.gridWidth is the text '2'"),
                                  (("spec",), {"mark": "bar", "encoding": 5}, "spec.encoding is the number 5"), (("layer",), ["x"], "layer entry 0 is the text 'x'"), (("layer",), [{"mark": "text", "encoding": {"text": 1}}], "layer[0].encoding.text is the number 1")):
            doc = json.loads(json.dumps(self.GOOD))
            del doc["title"]
            box = doc
            for k in path[:-1]:
                box = box[k]
            box[path[-1]] = value
            for extra in ((), ("--dashboard",)):
                with self.subTest(path=path, extra=extra):
                    code, found = self.lint(doc, *extra)
                    self.assertEqual(code, 1)
                    self.assertEqual([m.startswith(name) for c, m in found if c == "malformed"], [True], found)
                    if path != ("mark",) or isinstance(value, dict):  # without a mark there is nothing to give a title to
                        self.assertIn("missing-chart-title", [c for c, _ in found])

    def test_right_but_unusual_parts_are_quiet(self):
        doc = json.loads(json.dumps(self.GOOD))
        doc["encoding"]["x"] = {"field": {"repeat": "column"}, "type": "nominal", "axis": None}
        doc["encoding"]["color"] = None
        doc["encoding"]["y"].update(axis=False)
        doc["data"]["values"] = [{"a": ["x"], "b": {"c": 1}}, [1, 2], 3]
        doc["encoding"]["tooltip"] = [{"field": "a"}, {"field": "b"}]
        self.assertNotIn("malformed", [c for c, _ in self.lint(doc)[1]])
        nameless = {"vconcat": [dict(self.GOOD, mark={"tooltip": True}), self.GOOD]}
        self.assertNotIn("mixed-media", [c for c, _ in self.lint(nameless, "--dashboard")[1]])

    def test_true_is_the_default_and_false_is_none(self):
        """Vega-Lite draws axis, legend and scale the same for true as for an empty object, and for false as for null."""
        for key in ("axis", "legend", "scale"):
            for value, same in ((True, {}), (False, None)):
                with self.subTest(key=key, value=value):
                    seen = []
                    for v in (value, same):
                        doc = json.loads(json.dumps(self.GOOD))
                        doc["encoding"]["y"][key] = v
                        seen.append(self.lint(doc)[1])
                    self.assertEqual(*seen)
                    self.assertNotIn("malformed", [c for c, _ in seen[0]])

    def test_many_wrong_parts_are_cut_to_ten(self):
        found = [m for c, m in self.lint({"layer": [1] * 500 + [self.GOOD]})[1] if c == "malformed"]
        self.assertEqual((len(found), found[-1]), (11, "490 more parts have the wrong shape"))

    def test_byte_order_mark_is_read_and_other_bytes_are_named(self):
        self.assertNotEqual(self.lint(None, raw=b"\xef\xbb\xbf" + json.dumps(self.GOOD).encode())[0], 2)
        for raw in (b"\xff\xfe{", b"[" * 200_000, b""):
            code, said = self.lint(None, raw=raw)
            self.assertEqual(code, 2)
            self.assertIn("cannot read", said)


if __name__ == "__main__":
    unittest.main()
