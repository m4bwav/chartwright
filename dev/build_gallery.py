"""Builds the chart gallery: one picture per chart type in kb/charts/, and the wiki's Gallery pages.

    python dev/build_gallery.py check                              # every kb chart has one entry, every file exists
    python dev/build_gallery.py images --out ../chartwright.wiki/images [--only SLUG ...]
    python dev/build_gallery.py pages --wiki ../chartwright.wiki   # Gallery.md and one Gallery-*.md per group
                                                                   # (--ref BRANCH: link sources on a branch not yet merged)

The manifest is examples/gallery/gallery.json. Each chart entry holds either `build` (the arguments of
`cw.py build`, Vega-Lite target) or `src` (a hand-written Vega-Lite spec or matplotlib script under
examples/gallery/src/), plus `shows` (what the picture shows) and `formula` (how the data becomes marks).
The question, the "excels at" line, the limits and the target support come from the chart's kb file, so
the pages follow the knowledge base. `images` runs, from the repository root, the same commands the pages
print. Standard library only; the renderers are vl-convert-python and matplotlib.
"""
import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cw  # noqa: E402

MANIFEST = ROOT / "examples" / "gallery" / "gallery.json"
BLOB = "https://github.com/m4bwav/chartwright/blob/%s/%s"
SCALE = "1.2"


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def commands(slug, entry):
    """The command lines that make the picture, as the page prints them (run from the repository root)."""
    if "build" in entry:
        return [f"python scripts/cw.py build {entry['build']} --out {slug}.vl.json",
                f"python scripts/cw.py render --target vega-lite --in {slug}.vl.json --out {slug}.png --scale {SCALE}"]
    src = entry["src"]
    if src.endswith(".vl.json"):
        return [f"python scripts/cw.py render --target vega-lite --in {src} --out {slug}.png --scale {SCALE}"]
    return [f"python scripts/cw.py render --target matplotlib --in {src} --out {slug}.png"]


def problems(m=None):
    m = m or manifest()
    out, kb, seen = [], cw.charts(), {}
    for page in m["pages"]:
        for slug in page["charts"]:
            if slug in seen:
                out.append(f"{slug}: on two pages ({seen[slug]}, {page['page']})")
            seen[slug] = page["page"]
        if page["thumb"] not in page["charts"]:
            out.append(f"{page['page']}: thumbnail {page['thumb']} is not one of its charts")
    for slug in kb:
        if slug not in m["charts"]:
            out.append(f"{slug}: in kb/charts but not in the gallery manifest")
        elif slug not in seen:
            out.append(f"{slug}: in the manifest but on no page")
    for slug, e in m["charts"].items():
        if slug not in kb:
            out.append(f"{slug}: in the manifest but not in kb/charts")
        if ("build" in e) == ("src" in e):
            out.append(f"{slug}: needs exactly one of build or src")
        for key in ("shows", "formula"):
            if not e.get(key):
                out.append(f"{slug}: no {key}")
        if "src" in e and not (ROOT / e["src"]).is_file():
            out.append(f"{slug}: missing {e['src']}")
        if "build" in e:
            args = shlex.split(e["build"])
            data = args[args.index("--data") + 1] if "--data" in args else ""
            if not (ROOT / data).is_file():
                out.append(f"{slug}: missing data file {data}")
            if "--target" not in args or args[args.index("--target") + 1] != "vega-lite":
                out.append(f"{slug}: build entries use the vega-lite target")
    return out


def cmd_check(a):
    found = problems()
    for p in found:
        print(p)
    print(f"gallery: {len(manifest()['charts'])} charts, {len(found)} problems")
    return 1 if found else 0


def cmd_images(a):
    m, out = manifest(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    failed = []
    for slug, entry in m["charts"].items():
        if a.only and slug not in a.only:
            continue
        png = ROOT / f"{slug}.png"
        if png.exists():
            png.unlink()
        log = ""
        for line in commands(slug, entry):
            argv = shlex.split(line)
            r = subprocess.run([sys.executable, *argv[1:]], cwd=str(ROOT), capture_output=True, text=True)
            log += r.stdout + r.stderr
        spec = ROOT / f"{slug}.vl.json"
        if spec.exists():
            spec.unlink()
        if png.exists():
            shutil.move(str(png), str(out / png.name))
            print(f"ok   {slug}")
        else:
            failed.append(slug)
            print(f"FAIL {slug}: {log.strip()[-600:]}")
    print(f"images: {len(failed)} failed" + (": " + ", ".join(failed) if failed else ""))
    return 1 if failed else 0


def _sentence(s):
    s = " ".join(s.split())
    return s if s.endswith((".", "?", "!")) else s + "."


def _bullets(section):
    return [b.strip() for b in re.findall(r"^- (.+(?:\n(?!- |\n).+)*)", section or "", re.M)]


def _plain(s):
    """kb prose names other charts as `slug`; keep the code spans, drop nothing else."""
    return " ".join(s.split())


def item(slug, entry, chart, ref="master"):
    fm, secs = chart, cw.split_sections(chart["_body"])
    when = _bullets(secs.get("When to use"))
    excels = next((b for b in when if b.lower().startswith("excels at:")), "")
    nots = _bullets(secs.get("When not to use"))
    subs = _bullets(secs.get("Substitutes"))
    notes = [b for b in _bullets(secs.get("Notes")) if "written from" not in b]
    sup = fm.get("support", {})
    native = [t for t, v in sup.items() if v == "native"]
    approx = [t for t, v in sup.items() if v == "approx"]
    caps = []
    if fm.get("max_series"):
        caps.append("one series" if fm["max_series"] == 1 else f"about {fm['max_series']} series")
    if fm.get("max_categories"):
        caps.append(f"about {fm['max_categories']} categories")
    lines = [f"## [{fm['name']}]({BLOB % (ref, 'kb/charts/' + slug + '.md')})", ""]
    lead = _sentence(fm["question"])
    if excels:
        lead += " " + _sentence(_plain(excels))
    lines += [lead + " The picture: " + _sentence(entry["shows"]), ""]
    lines += [f"![{fm['name']}](images/{slug}.png)", "", "```sh", *commands(slug, entry), "```", ""]
    if "src" in entry:
        lines += [f"The source is [{entry['src']}]({BLOB % (ref, entry['src'])}), written by hand: `cw.py build` has no "
                  f"Vega-Lite recipe for this chart.", ""]
    lines += ["**Formula.** " + entry["formula"], ""]
    note = [f"Family: {fm['family']}."]
    if nots:
        note.append("Not for: " + _sentence(_plain(nots[0])[0].lower() + _plain(nots[0])[1:]))
    if subs:
        note.append("Instead: " + _sentence(_plain(subs[0])[0].lower() + _plain(subs[0])[1:]))
    note.append(f"Evidence: {fm.get('evidence', 'unrated')}." + (f" Reads well up to {' and '.join(caps)}." if caps else ""))
    if native:
        note.append("Native in " + ", ".join(native) + ".")
    if approx:
        note.append("Approximate in " + ", ".join(approx) + ".")
    for n in notes:
        note.append("Note " + _sentence(_plain(n)))
    lines += ["**Notes.** " + " ".join(note), ""]
    return lines


def anchor(heading):
    """The id GitHub gives a heading: lower case, punctuation dropped, spaces to hyphens."""
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", heading.lower()))


def cmd_pages(a):
    m, kb, wiki = manifest(), cw.charts(), Path(a.wiki)
    found = problems(m)
    if found:
        print("\n".join(found))
        return 1
    branch_note = "" if a.ref == "master" else (f" Until the `{a.ref}` branch is merged, clone that branch: "
                                                f"`git clone --branch {a.ref} https://github.com/m4bwav/chartwright`.")
    index = [m["intro"] + branch_note, ""]
    for page in m["pages"]:
        n = len(page["charts"])
        index += [f'<a href="{page["page"]}"><img src="images/{page["thumb"]}.png" width="200" align="left" '
                  f'alt="{kb[page["thumb"]]["name"]}"></a> **[{page["title"]}]({page["page"]})**: '
                  f'{page["blurb"]} ({n}).<br clear="left">', ""]
        body = [f"{page['title']}: {page['blurb']}. One part of the [Gallery](Gallery); the others are in the sidebar. "
                f"{m['page_note']}{branch_note}", ""]
        for slug in page["charts"]:
            body += item(slug, m["charts"][slug], kb[slug], a.ref)
        (wiki / f"{page['page']}.md").write_text("\n".join(body).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {page['page']}.md ({n} charts)")
    where = {slug: page["page"] for page in m["pages"] for slug in page["charts"]}
    index += ["## Every chart, A to Z", ""]
    index += [", ".join(f"[{kb[s]['name']}]({where[s]}#{anchor(kb[s]['name'])})" for s in sorted(where, key=lambda s: kb[s]["name"].lower())) + ".", ""]
    (wiki / "Gallery.md").write_text("\n".join(index).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    print(f"wrote Gallery.md ({len(m['pages'])} groups, {len(m['charts'])} charts)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check", help="name each chart of the knowledge base without an entry, and each missing file").set_defaults(fn=cmd_check)
    p = sp.add_parser("images", help="draw the pictures")
    p.add_argument("--out", required=True, help="folder for the pictures"); p.add_argument("--only", nargs="*", help="only these charts"); p.set_defaults(fn=cmd_images)
    p = sp.add_parser("pages", help="write Gallery.md and one page per group of charts")
    p.add_argument("--wiki", required=True, help="clone of the wiki repository"); p.add_argument("--ref", default="master", help="branch or tag the links to the knowledge base point to (default master)"); p.set_defaults(fn=cmd_pages)
    a = ap.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
