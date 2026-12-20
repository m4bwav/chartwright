"""Tests for the chart gallery (examples/gallery/, dev/build_gallery.py). Standard library only.

They need no renderer: every `build` entry is built to a spec, every hand-written source is parsed or compiled,
and the manifest is checked against kb/charts/. Drawing the pictures is `python dev/build_gallery.py images`.
"""
import io, json, shlex, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "dev"))
import cw  # noqa: E402
import build_gallery  # noqa: E402


class GalleryTests(unittest.TestCase):
    def setUp(self):
        self.m = build_gallery.manifest()

    def test_every_kb_chart_is_in_the_gallery_once(self):
        self.assertEqual(build_gallery.problems(self.m), [])
        on_pages = [s for page in self.m["pages"] for s in page["charts"]]
        self.assertEqual(sorted(on_pages), sorted(cw.charts()))

    def test_pages_stay_short(self):
        # the wiki check warns past 15 pictures on a page
        for page in self.m["pages"]:
            self.assertLessEqual(len(page["charts"]), 15, page["page"])

    def test_build_entries_build(self):
        for slug, entry in self.m["charts"].items():
            if "build" not in entry:
                continue
            args = shlex.split(entry["build"])
            args[args.index("--data") + 1] = str(ROOT / args[args.index("--data") + 1])
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cw.main(["--strict", "build", *args])
            self.assertEqual(rc, 0, f"{slug}: {buf.getvalue()[:200]}")
            spec = json.loads(buf.getvalue())
            self.assertIn("title", spec, slug)

    def test_hand_written_sources_parse(self):
        for slug, entry in self.m["charts"].items():
            if "src" not in entry:
                continue
            path = ROOT / entry["src"]
            text = path.read_text(encoding="utf-8")
            if path.name.endswith(".vl.json"):
                self.assertIn("vega-lite", json.loads(text)["$schema"], slug)
            else:
                compile(text, str(path), "exec")
                self.assertIn(f'fig.savefig("{slug}.png")', text, slug)

    def test_commands_are_the_ones_the_pages_print(self):
        first = build_gallery.commands("line", self.m["charts"]["line"])
        self.assertTrue(first[0].startswith("python scripts/cw.py build --chart line --target vega-lite"))
        self.assertIn("--out line.png", first[1])
        self.assertEqual(build_gallery.commands("chord", self.m["charts"]["chord"]),
                         ["python scripts/cw.py render --target matplotlib --in examples/gallery/src/chord.py --out chord.png"])

    def test_pages_write_and_link_the_ref(self):
        with tempfile.TemporaryDirectory() as d:
            buf = io.StringIO()
            with redirect_stdout(buf):
                build_gallery.main(["pages", "--wiki", d, "--ref", "some-branch"])
            index = (Path(d) / "Gallery.md").read_text(encoding="utf-8")
            self.assertEqual(index.count("<img "), len(self.m["pages"]))
            page = (Path(d) / (self.m["pages"][0]["page"] + ".md")).read_text(encoding="utf-8")
            self.assertIn("blob/some-branch/kb/charts/line.md", page)
            self.assertIn("**Formula.**", page)
            self.assertNotIn("\r", page)


if __name__ == "__main__":
    unittest.main()
