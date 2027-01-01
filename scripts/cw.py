#!/usr/bin/env python3
"""cw.py - chartwright command line. Pure standard library, Windows/macOS/Linux.

The agent reads kb/INDEX.md (compact) instead of the whole knowledge base, asks
`pick` for a ranked, reasoned recommendation, asks `show` for only the sections it
needs, and asks `build` to turn a CSV plus column names into a chart spec so the
data never has to pass through the model. list, pick and lint print JSON with
--json, data and doctor always do. Every command fails soft (exit 0 with a note)
unless --strict; asked for a file (`render`, `build --out`), it exits 1 when it wrote none.

Commands
  index                         compile kb/charts/*.md + kb/targets/*.md -> kb/index.json, kb/INDEX.md
  validate                      lint the knowledge base against kb/SCHEMA.md
  list [--family F] [--target T]
  show <slug> [--section S ...] [--target T]     S in: when, not, substitutes, evidence, accessibility, build, notes, all
  pick --question "..." [--shape "time,q"] [--series N] [--categories N] [--target T] [--top 3]
  data FILE.csv                 profile a CSV (column kinds, ranges, shape guess) without reading it into the model
  build --chart SLUG --target T --data FILE.csv --x COL --y COL [--series COL] [--title T] [--out FILE] [--html]
                                --chart table: --target markdown|html|terminal, --y one or more columns, --flag total keepOrder
  render --target T --in SPEC --out FILE          vega-lite -> svg/png/pdf/html (vl_convert); mermaid -> svg/png (mmdc); matplotlib -> runs the script
  new-chart SLUG --name N --family F [--shapes ...]
  new-target SLUG --name N --kind K
  note SLUG "text"              append a dated note to the chart (or target) file
  tested SLUG --platform P "text"   record that a target was tested on a platform
  lint SPEC.json                integrity checks on a Vega-Lite spec (--strict: exit 1 on a fail finding)
  lint NOTES.md [--fix]         the number columns of every Markdown table; --fix right-aligns them
  doctor                        which renderers are available on this machine
  targets                       list render targets
"""
from __future__ import annotations
import argparse, bisect, csv, datetime as dt, errno, html, json, math, os, random, re, shutil, subprocess, sys, tempfile, unicodedata
from decimal import ROUND_HALF_UP, Context, Decimal
from pathlib import Path

# npx runs exactly this version when mmdc is not installed (an unpinned launcher would run whatever npm serves that day).
MERMAID_CLI = "@mermaid-js/mermaid-cli@12.2.0"

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "kb"
CHARTS = KB / "charts"
TARGETS = KB / "targets"
TODAY = dt.date.today().isoformat()
FAMILIES = ["deviation", "correlation", "ranking", "distribution", "change-over-time", "magnitude",
            "part-to-whole", "spatial", "flow", "hierarchy", "relationship", "single-value", "table"]
SUPPORT_LEVELS = ["native", "approx", "image", "none"]
SECTIONS = ["When to use", "When not to use", "Substitutes", "Evidence", "Accessibility", "Build", "Notes"]
SECTION_KEYS = {"when": "When to use", "not": "When not to use", "substitutes": "Substitutes", "evidence": "Evidence",
                "accessibility": "Accessibility", "build": "Build", "notes": "Notes"}
STRICT = False
_problems: list[str] = []
_FLAGS: set[str] = set()


def a_flag(name: str) -> bool:
    return name in _FLAGS


# ---------------------------------------------------------------- tiny YAML
def _split_list(s: str) -> list[str]:
    out, cur, q = [], "", None
    for ch in s:
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            cur += ch
        elif ch == ",":
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def _scalar(v: str):
    v = v.strip()
    if v in ("", "~", "null"):
        return None
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [] if not inner else [_scalar(x) for x in _split_list(inner)]
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v in ("true", "false"):
        return v == "true"
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    block, body = text[3:end].strip("\n"), text[end + 4:]
    data: dict = {}
    cur_key, cur_map = None, None
    for raw in block.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        line = raw.strip()
        if indent == 0:
            cur_map = None
            if line.startswith("- "):
                continue
            key, _, val = line.partition(":")
            key = key.strip()
            if val.strip() == "":
                data[key] = {}
                cur_key, cur_map = key, data[key]
            else:
                data[key] = _scalar(val)
                cur_key = key
        else:
            if line.startswith("- "):
                if not isinstance(data.get(cur_key), list):
                    data[cur_key] = []
                data[cur_key].append(_scalar(line[2:]))
            elif cur_map is not None:
                k, _, v = line.partition(":")
                cur_map[k.strip()] = _scalar(v)
    return data, body


def split_sections(body: str) -> dict[str, str]:
    """Top-level '## ' headings -> text. '### ' subsections stay inside their parent."""
    out: dict[str, str] = {}
    cur, buf = None, []
    for line in body.splitlines():
        if line.startswith("## "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip("\n")
            cur, buf = line[3:].strip(), []
        else:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip("\n")
    return out


def subsections(text: str) -> dict[str, str]:
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        if line.startswith("### "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip("\n")
            cur, buf = line[4:].strip(), []
        else:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip("\n")
    return out


# ---------------------------------------------------------------- loading
def load_dir(folder: Path) -> dict[str, dict]:
    items = {}
    for p in sorted(folder.glob("*.md")):
        if p.name.upper() in ("INDEX.MD", "README.MD"):
            continue
        fm, body = parse_frontmatter(p.read_text(encoding="utf-8"))
        fm["_path"] = str(p)
        fm["_body"] = body
        fm.setdefault("slug", p.stem)
        items[fm["slug"]] = fm
    return items


def charts() -> dict[str, dict]:
    return load_dir(CHARTS)


def targets() -> dict[str, dict]:
    return load_dir(TARGETS)


def problem(msg: str):
    _problems.append(msg)


# ---------------------------------------------------------------- index
def cmd_index(a):
    ch, tg = charts(), targets()
    keys = ("slug", "name", "family", "also", "question", "shapes", "goals", "max_series", "max_categories",
            "evidence", "popularity", "status", "support", "aliases", "last_verified")
    rows = [{k: c.get(k) for k in keys} for c in ch.values()]
    trows = [{k: t.get(k) for k in ("slug", "name", "kind", "renders_in", "version_checked", "renderer", "last_verified", "tested")}
             for t in tg.values()]
    idx = {"generated": TODAY, "charts": rows, "targets": trows, "families": FAMILIES}
    _rewrite(KB / "index.json", json.dumps(idx, indent=1, ensure_ascii=False) + "\n")
    tslugs = list(tg.keys())
    lines = ["# Chart index (generated by `cw.py index`; do not edit)", "",
             f"{len(rows)} chart types, {len(trows)} targets, generated {TODAY}. Read this first; open a chart file only for the section you need (`cw.py show <slug> --section when`). "
             "Every slug links its file, so the knowledge base also reads as a graph (Obsidian, GitHub); the schema is [SCHEMA.md](SCHEMA.md), the rules are listed at the end, the plugin is [../README.md](../README.md).",
             "", "Support: N native, A approximate, I image only, . none. Target columns in order: " + ", ".join(tslugs), "",
             "| slug | family | question | shapes | series/cat cap | evid | pop | " + " ".join(tslugs) + " |",
             "|---|---|---|---|---|---|---|---|"]
    abbr = {"native": "N", "approx": "A", "image": "I", "none": ".", None: "?"}
    for r in rows:
        sup = r.get("support") or {}
        cells = "".join(abbr.get(sup.get(t), "?") for t in tslugs)
        caps = f"{r.get('max_series') or '-'}/{r.get('max_categories') or '-'}"
        lines.append(f"| [{r['slug']}](charts/{r['slug']}.md) | {r['family']} | {r.get('question') or ''} | {' '.join(str(s) for s in (r.get('shapes') or []))} | {caps} | "
                     f"{str(r.get('evidence') or '?')[:1]} | {r.get('popularity') or '?'} | {cells} |")
    lines += ["", "## Families", "", ", ".join(FAMILIES), "", "## Targets", ""]
    for t in trows:
        tested = t.get("tested")
        tested_s = "untested anywhere" if tested in (None, "untested", []) else "tested: " + "; ".join(str(v).split(":")[0] for v in (tested if isinstance(tested, list) else [tested]))
        lines.append(f"- **[{t['slug']}](targets/{t['slug']}.md)** ({t.get('kind')}): {t.get('name')}; renders in {', '.join(t.get('renders_in') or [])}; renderer `{t.get('renderer')}`; {tested_s}")
    rules = sorted(p for p in (KB / "rules").glob("*.md"))
    if rules:
        lines += ["", "## Rules", ""]
        for p in rules:
            first = next((ln.lstrip("# ").strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("# ")), p.stem)
            lines.append(f"- [{first}](rules/{p.name})")
    _rewrite(KB / "INDEX.md", "\n".join(lines) + "\n")
    print(f"indexed {len(rows)} charts, {len(trows)} targets -> kb/index.json, kb/INDEX.md")


# ---------------------------------------------------------------- validate
SHAPE_RE = r"(time|q|n|o|geo|hier|flow|text)\+?(,(time|q|n|o|geo|hier|flow|text)\+?)*(\*n)?"


def cmd_validate(a):
    _problems.clear()
    ch, tg = charts(), targets()
    tslugs = set(tg.keys())
    req = ["name", "slug", "family", "question", "shapes", "goals", "evidence", "popularity", "status", "support", "last_verified"]
    for slug, c in ch.items():
        p = Path(c["_path"]).name
        for k in req:
            if c.get(k) in (None, "", [], {}):
                problem(f"{p}: missing frontmatter '{k}'")
        if c.get("family") not in FAMILIES:
            problem(f"{p}: family '{c.get('family')}' not in {FAMILIES}")
        for f in c.get("also") or []:
            if f not in FAMILIES:
                problem(f"{p}: also-family '{f}' unknown")
        if c.get("slug") != Path(c["_path"]).stem:
            problem(f"{p}: slug '{c.get('slug')}' != file name")
        for s in c.get("shapes") or []:
            if not re.fullmatch(SHAPE_RE, str(s)):
                problem(f"{p}: bad shape '{s}'")
        sup = c.get("support") or {}
        for t, lvl in sup.items():
            if t not in tslugs:
                problem(f"{p}: support target '{t}' has no kb/targets/{t}.md")
            if lvl not in SUPPORT_LEVELS:
                problem(f"{p}: support level '{lvl}' for {t} not in {SUPPORT_LEVELS}")
        for t in sorted(tslugs - set(sup)):
            problem(f"{p}: no support entry for target '{t}'")
        secs = split_sections(c["_body"])
        for s in SECTIONS:
            if s not in secs:
                problem(f"{p}: missing section '## {s}'")
        build = subsections(secs.get("Build", ""))
        for t, lvl in sup.items():
            if lvl in ("native", "approx") and t not in build:
                problem(f"{p}: support says {t}={lvl} but no '### {t}' under Build")
        if "TODO" in c["_body"] or "TODO" in json.dumps({k: v for k, v in c.items() if not k.startswith("_")}):
            problem(f"{p}: contains TODO")
        if c.get("evidence") not in ("high", "medium", "low"):
            problem(f"{p}: evidence must be high|medium|low")
        if c.get("popularity") not in ("core", "common", "niche", "rising", "declining"):
            problem(f"{p}: popularity must be core|common|niche|rising|declining")
    for slug, t in tg.items():
        p = Path(t["_path"]).name
        for k in ("name", "slug", "kind", "renderer", "last_verified", "tested"):
            if t.get(k) in (None, ""):
                problem(f"{p}: missing frontmatter '{k}'")
        secs = split_sections(t["_body"])
        for s in ("What it can draw", "Syntax essentials", "Limits", "Render", "Notes"):
            if s not in secs:
                problem(f"{p}: missing section '## {s}'")
    if _problems:
        print(f"{len(_problems)} problem(s):")
        for m in _problems:
            print("  -", m)
    else:
        print(f"ok: {len(ch)} charts, {len(tg)} targets valid")
    return 1 if _problems else 0


# ---------------------------------------------------------------- list / show
def cmd_list(a):
    ch = charts()
    rows = []
    for slug, c in ch.items():
        if a.family and c.get("family") != a.family and a.family not in (c.get("also") or []):
            continue
        if a.target and (c.get("support") or {}).get(a.target) in (None, "none"):
            continue
        rows.append((slug, c.get("family"), c.get("question")))
    if a.json:
        print(json.dumps([{"slug": s, "family": f, "question": q} for s, f, q in rows], indent=1))
    else:
        for s, f, q in rows:
            print(f"{s:22} {str(f):18} {q}")


def cmd_show(a):
    ch, tg = charts(), targets()
    item = ch.get(a.slug) or tg.get(a.slug)
    if not item:
        print(f"no chart or target '{a.slug}'")
        return 1
    secs = split_sections(item["_body"])
    want = a.section or ["when", "not", "substitutes"]
    if "all" in want:
        want = list(SECTION_KEYS)
    fm = {k: v for k, v in item.items() if not k.startswith("_")}
    out = [f"# {item.get('name')} ({a.slug})",
           f"family: {fm.get('family')}  shapes: {fm.get('shapes')}  caps: series {fm.get('max_series')} / categories {fm.get('max_categories')}  evidence: {fm.get('evidence')}  popularity: {fm.get('popularity')}", ""]
    for w in want:
        title = SECTION_KEYS.get(w, w)
        text = secs.get(title)
        if text is None:
            continue
        if title == "Build" and a.target:
            sub = subsections(text)
            text = sub.get(a.target, f"(no {a.target} recipe)")
            title = f"Build: {a.target}"
        out += [f"## {title}", text, ""]
    print("\n".join(out))


# ---------------------------------------------------------------- pick
STOP = set("a an the of for to in on by with and or as at is are be show me make plot chart graph draw please want need i we it this that".split())
SYN = {  # request words -> goal vocabulary used in chart frontmatter `goals`
    "trend": ["trend", "over time"], "trends": ["trend", "over time"], "timeline": ["over time", "sequence", "events"], "history": ["over time"],
    "long": ["magnitude", "duration"], "much": ["magnitude"], "big": ["magnitude"], "duration": ["magnitude", "duration"], "minutes": ["magnitude"], "hours": ["magnitude"],
    "compare": ["comparison", "magnitude"], "comparison": ["comparison"], "rank": ["ranking"], "ranking": ["ranking"], "top": ["ranking"], "largest": ["ranking"],
    "share": ["part-to-whole", "proportion"], "shares": ["part-to-whole"], "proportion": ["part-to-whole"], "percent": ["part-to-whole"], "percentage": ["part-to-whole"],
    "breakdown": ["part-to-whole", "composition"], "composition": ["part-to-whole", "composition"], "makeup": ["part-to-whole"],
    "distribution": ["distribution"], "spread": ["distribution"], "histogram": ["distribution"], "outliers": ["distribution"], "quartiles": ["distribution"],
    "correlation": ["correlation"], "relationship": ["correlation"], "relate": ["correlation"], "versus": ["correlation", "comparison"], "vs": ["correlation", "comparison"],
    "flow": ["flow"], "flows": ["flow"], "funnel": ["flow", "stages"], "conversion": ["flow", "stages"], "drop-off": ["stages", "flow"], "dropoff": ["stages", "flow"], "signup": ["stages"], "checkout": ["stages"], "budget": ["part-to-whole", "magnitude"], "migration": ["flow"],
    "map": ["spatial"], "region": ["spatial"], "regions": ["spatial"], "country": ["spatial"], "countries": ["spatial"], "geographic": ["spatial"], "states": ["spatial"], "county": ["spatial"],
    "hierarchy": ["hierarchy"], "nested": ["hierarchy"], "tree": ["hierarchy"], "folders": ["hierarchy"],
    "network": ["relationship"], "connections": ["relationship"], "dependencies": ["relationship"], "graph": ["relationship"],
    "kpi": ["single-value"], "metric": ["single-value"], "target": ["deviation", "single-value"], "deviation": ["deviation"], "difference": ["deviation"], "delta": ["deviation"], "variance": ["deviation"], "profit": ["deviation"], "loss": ["deviation"],
    "schedule": ["schedule"], "gantt": ["schedule"], "tasks": ["schedule"], "milestones": ["schedule"], "project": ["schedule"],
    "price": ["price", "over time"], "prices": ["price", "over time"], "stock": ["price", "ohlc"], "candlestick": ["ohlc"], "revenue": ["magnitude"], "sales": ["magnitude"],
    "survey": ["likert", "ordinal"], "likert": ["likert"], "agree": ["likert"], "sentiment": ["likert"],
    "before": ["before-after", "change"], "after": ["before-after"], "cumulative": ["cumulative"], "running": ["cumulative"],
    "seasonal": ["seasonal", "over time"], "calendar": ["calendar", "over time"], "daily": ["over time", "calendar"], "monthly": ["over time"], "weekly": ["over time"], "yearly": ["over time"], "year": ["over time"], "years": ["over time"], "time": ["over time"], "date": ["over time"],
    "density": ["distribution"], "many": ["large-n"], "thousands": ["large-n"], "millions": ["large-n"],
    "progress": ["single-value", "progress"], "goal": ["single-value", "deviation"], "gauge": ["single-value"],
    "steps": ["stages", "flow"], "stages": ["stages", "flow"], "pipeline": ["stages", "flow"],
    "rating": ["ordinal"], "score": ["magnitude"], "scores": ["magnitude", "distribution"],
    "matrix": ["matrix"], "grid": ["matrix"], "table": ["table"],
}


GENERIC = {"each", "every", "one", "does", "take", "takes", "long", "much", "many", "what", "which", "show", "chart", "graph", "plot", "per", "value", "values"}


def _tokens(s: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9\-]+", s.lower()) if w not in STOP]


_AREA_PICKS = {"bubble", "bubble-map", "treemap", "choropleth", "heatmap", "circle-packing", "cartogram", "dot-density-map"}
_PRECISION_Q = re.compile(r"how much (more|less|bigger|smaller|larger|higher|lower)|\bcompar\w*|\brank\w*|\bversus\b|\bvs\b|"
                          r"\b(bigger|larger|smaller|higher|lower|more|less) than\b|\bexact\w*|\bwhich \w+ (has|have|is|are) (the )?(most|least|highest|lowest)", re.I)
_GEO_Q = re.compile(r"\b(where|maps?|geograph\w*|region\w*|countr\w*|states?|cit(y|ies)|count(y|ies)|provinc\w*|district\w*|world\w*|"
                    r"global\w*|location\w*|near\w*|spatial\w*|neighbo\w*|continent\w*|postcodes?|zip|latitude|longitude|places?|"
                    r"areas?|nationwide|national|europe\w*|asia\w*|africa\w*|americ\w*|us|uk|eu)\b", re.I)


def pick_cautions(slug, family, question) -> list[str]:
    """Book cautions on a pick (Cairo 2013 ch. 2, 6): area and colour serve pattern, position serves 'how much more';
    a map earns its place only when location is part of the finding."""
    out = []
    if slug in _AREA_PICKS and _PRECISION_Q.search(question or ""):
        out.append("precision-on-area: the question asks how much or which ranks, which area and shade answer poorly; use a sorted bar or dot plot (a small locator map at most) (Cairo 2013 ch. 2, 6)")
    if family == "spatial" and question and not _GEO_Q.search(question):
        out.append("map-not-needed: nothing in the question is about where; a sorted bar or dot plot reads faster (Cairo 2013 ch. 2)")
    return out


def cmd_pick(a):
    ch = charts()
    q = a.question or ""
    words = _tokens(q)
    goals: list[str] = []
    for w in words:
        goals += SYN.get(w, [])
    goals = list(dict.fromkeys(goals + words))
    shape = a.shape
    results = []
    for slug, c in ch.items():
        if c.get("status") == "deprecated":
            continue
        score, why, warn = 0.0, [], []
        cg = [str(g).lower() for g in (c.get("goals") or [])]
        names = [str(c.get("name", "")).lower()] + [str(x).lower() for x in (c.get("aliases") or [])] + [slug.replace("-", " ")]
        # exact word match; plurals only for multi-word or long names ("steps" must not name the step chart)
        if any(n and re.search(r"\b" + re.escape(n) + (r"s?\b" if " " in n or len(n) > 6 else r"\b"), q.lower()) for n in names):
            score += 6
            why.append("named in request")
        hits = [g for g in goals if any(g == x or (len(g) > 3 and g not in GENERIC and g in x) for x in cg)]
        if hits:
            score += 1.5 * len(set(hits))
            why.append("goals: " + ", ".join(sorted(set(hits))))
        fam = c.get("family")
        if fam in goals:
            score += 3
            why.append(f"family {fam}")
        elif any(f in goals for f in (c.get("also") or [])):
            score += 1.5
            why.append("secondary family")
        if shape:
            shapes = [str(s) for s in (c.get("shapes") or [])]
            if shape in shapes:
                score += 3
                why.append(f"shape {shape}")
            elif any(s.replace("*n", "") == shape.replace("*n", "") for s in shapes):
                score += 1.5
                why.append("shape family")
            else:
                score -= 3
        ms, mc = c.get("max_series") or 0, c.get("max_categories") or 0
        if a.series and ms and a.series > ms:
            score -= 2
            warn.append(f"{a.series} series > cap {ms}: facet (small multiples) or fold to Other")
        if a.categories and mc and a.categories > mc:
            score -= 2
            warn.append(f"{a.categories} categories > cap {mc}")
        if a.target:
            lvl = (c.get("support") or {}).get(a.target, "none")
            if lvl == "none":
                score -= 4
                warn.append(f"not drawable in {a.target}")
            elif lvl == "image":
                score -= 1
                warn.append(f"{a.target}: image only")
            elif lvl == "approx":
                score -= 0.5
                warn.append(f"{a.target}: approximate")
        warn += pick_cautions(slug, fam, q)
        score += {"high": 0.5, "medium": 0.25}.get(c.get("evidence"), 0)
        score += {"core": 0.5, "common": 0.25, "rising": 0.25, "declining": -0.5}.get(c.get("popularity"), 0)
        if score > 0:
            results.append({"slug": slug, "name": c.get("name"), "score": round(score, 2), "why": why, "warnings": warn,
                            "family": fam, "question": c.get("question")})
    results.sort(key=lambda r: (-r["score"], r["slug"]))
    top = results[: a.top]
    out = {"question": q, "goals": goals, "shape": shape, "picks": top,
           "next": "cw.py show <slug> --section when not substitutes; then cw.py build ...; palette and marks: the dataviz skill when present"}
    if not top:
        out["note"] = "no match; give --shape or a goal word, or research the request with chartwright-curate"
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for i, r in enumerate(top, 1):
            print(f"{i}. {r['slug']} ({r['score']}): {r['name']} - {r['question']}")
            if r["why"]:
                print("   why:", "; ".join(r["why"]))
            for w in r["warnings"]:
                print("   warn:", w)
        if not top:
            print(out["note"])


# ---------------------------------------------------------------- data
def read_csv(path: str) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return list(r.fieldnames or []), rows


def _num(v):
    try:
        n = float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) else None  # "NaN" and "inf" in a file are missing values; no chart syntax reads them


def _is_time(v) -> bool:
    return bool(re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?([T ]\d{2}:\d{2}(:\d{2})?)?|\d{4}-Q[1-4]|\d{1,2}/\d{1,2}/\d{2,4}", str(v).strip()))


def _is_date(v) -> bool:
    """A time label that a browser reads as a date. "2026-Q1" is a time label and no date."""
    return _is_time(v) and "Q" not in str(v)


def cmd_data(a):
    cols, rows = read_csv(a.data)
    prof = {"file": a.data, "rows": len(rows), "columns": []}
    for c in cols:
        vals = [r[c] for r in rows if r.get(c) not in (None, "")]
        nums = [_num(v) for v in vals]
        if vals and all(_is_time(v) for v in vals):
            kind, extra = "time", {"first": min(vals), "last": max(vals)}
        elif vals and all(n is not None for n in nums):
            kind, extra = "q", {"min": min(nums), "max": max(nums)}
        else:
            distinct = sorted(set(vals))
            kind, extra = "n", {"distinct": len(distinct), "sample": distinct[:8]}
        prof["columns"].append({"name": c, "kind": kind, "non_empty": len(vals), **extra})
    prof["shape_guess"] = ",".join(c["kind"] for c in prof["columns"])
    prof["warnings"] = data_checks(cols, rows)
    print(json.dumps(prof, indent=1))
    return 1 if STRICT and any(w["code"] in ("bad-dates", "duplicate-keys") for w in prof["warnings"]) else 0


def data_checks(cols, rows, today=None) -> list[dict]:
    """Pre-chart data report (Dale 2016 ch. 3, 9; Cairo 2019 ch. 3). Row numbers count the header as row 1."""
    out = []
    kinds = {}
    for c in cols:
        raw = [r.get(c) for r in rows]
        blank = sum(1 for v in raw if v is not None and v != "" and not str(v).strip())
        empty = sum(1 for v in raw if v in (None, ""))
        if blank:
            out.append({"code": "blank-strings", "column": c, "message": f"{blank} cells in '{c}' hold only spaces: treat them as missing, not as a value"})
        vals = [(i + 2, str(v).strip()) for i, v in enumerate(raw) if v not in (None, "") and str(v).strip()]
        if not vals:
            continue
        t = [n for n, v in vals if _is_time(v)]
        q = [n for n, v in vals if _num(v) is not None]
        if len(t) == len(vals):
            kinds[c] = "time"
        elif len(t) >= 0.8 * len(vals) and len(q) < len(vals):
            bad = [n for n, v in vals if not _is_time(v)]
            out.append({"code": "bad-dates", "column": c, "message": f"{len(bad)} values in date column '{c}' do not parse as dates (rows {', '.join(map(str, bad[:5]))}): fix them before charting"})
            kinds[c] = "time"
        elif q and len(q) < len(vals):
            if len(q) >= 0.5 * len(vals):
                bad = [n for n, v in vals if _num(v) is None]
                out.append({"code": "mixed-types", "column": c, "message": f"'{c}' is mostly numbers but {len(bad)} values are text (rows {', '.join(map(str, bad[:5]))}): a builder reads it as categories"})
            kinds[c] = "n"
        elif q:
            kinds[c] = "q"
            nums = [_num(v) for _, v in vals]
            mode = max(set(nums), key=nums.count)
            share = nums.count(mode) / len(nums)
            if len(nums) >= 10 and share >= 0.3 and (mode == 0 or (mode != 0 and abs(mode) in (1, 9, 99, 999, 9999, 100, 1000))):
                out.append({"code": "fallback-value", "column": c, "message": f"{share:.0%} of '{c}' is exactly {mode:g}: check it is a real value and not a default for missing data (Cairo 2019 ch. 3; 30% is reader-set)"})
        else:
            kinds[c] = "n"
        if empty and kinds.get(c) in ("q", "time"):
            out.append({"code": "missing", "column": c, "message": f"{empty} empty cells in '{c}': decide whether a chart shows them as gaps or drops them, and say so"})
    keys = [c for c in cols if kinds.get(c) in ("time", "n")]
    if keys and len(keys) < len(cols):
        seen, dup = {}, []
        for i, r in enumerate(rows):
            k = tuple(str(r.get(c, "")).strip() for c in keys)
            if k in seen:
                dup.append(i + 2)
            seen.setdefault(k, i + 2)
        if dup:
            out.append({"code": "duplicate-keys", "column": ",".join(keys), "message": f"{len(dup)} rows repeat the same {', '.join(keys)} (rows {', '.join(map(str, dup[:5]))}): cw.py build sums them, which double-counts true duplicates; dedupe by key first or pass --agg"})
    return out + _modelled_values(cols, rows, kinds, today)


# harvestwright: ishandutta2007-economics-plots https://github.com/ishandutta2007/economics_plots tier A 2026-12-22
# modelled_values: rows that hold a forecast or filled-in values and do not say so.
_MIN_RUN = 5      # rows in one straight or constant-growth stretch, both measured ends included
_MIN_FILLED = 5   # rows between such ends, in one series, before a warning
_STEEP = 20       # the mean step must be this many times the column's last printed digit; below it rounding looks straight


def _filled_runs(vals, tol, growth=False) -> list[tuple[int, int]]:
    """Stretches (first, last) where every value lies on one straight line, or one constant growth rate, to within the
    last printed digit. The range of slopes still possible from the first value only narrows. A long stretch that is too
    flat is left by an eighth of its length at a time, so a flat column costs a fixed number of passes, not one per row."""
    if growth:
        if min(vals) <= 0:
            return []
        tols, vals = [tol / v for v in vals], [math.log(v) for v in vals]
    else:
        tols = [tol] * len(vals)
    runs, i, n = [], 0, len(vals)
    while i < n - 1:
        lo, hi, j = -math.inf, math.inf, i + 1
        while j < n:
            t = tols[i] + tols[j]
            lo2 = max(lo, (vals[j] - vals[i] - t) / (j - i))
            hi2 = min(hi, (vals[j] - vals[i] + t) / (j - i))
            if lo2 > hi2:
                break
            lo, hi, j = lo2, hi2, j + 1
        j -= 1
        if j - i + 1 >= _MIN_RUN and abs(vals[j] - vals[i]) / (j - i) >= _STEEP * max(tols[i], tols[j]):
            runs.append((i, j))
            i = j
        else:
            i += max(1, (j - i) // 8)
    return runs


def _counter_with_gaps(vals, tol) -> bool:
    """One equal step all the way, but for single jumps with that step on both sides: ticket numbers with some missing."""
    steps = [b - a for a, b in zip(vals, vals[1:])]
    usual = sorted(steps)[len(steps) // 2]
    odd = [abs(s - usual) > 4 * tol for s in steps]
    return any(odd) and not (odd[0] or odd[-1] or any(a and b for a, b in zip(odd, odd[1:])))


def _modelled_values(cols, rows, kinds, today=None) -> list[dict]:
    today = today or dt.date.today()
    out = []
    times = [c for c in cols if kinds.get(c) == "time"
             and (re.search(r"(?i)year|date|month|quarter|period|time|week|day|^(yr|fy|ds|t|x)$", c)
                  or any(not re.fullmatch(r"\d{4}", str(r.get(c) or "").strip()) for r in rows if r.get(c)))]
    if not times:
        return out
    tcol = times[0]

    labels = [str(r.get(tcol) or "").strip() for r in rows]
    day_first = any(re.match(r"(1[3-9]|[23]\d)/", v) for v in labels)  # 31/12/2023; else the month leads

    def later(v):  # a period counts once it starts after today
        if re.fullmatch(r"\d{4}", v):
            return today.year < int(v) <= today.year + 200
        q = re.fullmatch(r"(\d{4})-Q([1-4])", v)
        v = f"{q[1]}-{3 * int(q[2]) - 2:02d}" if q else _date_key(v, day_first)
        return bool(re.match(r"\d{4}-\d{2}", v)) and v[:10] > today.isoformat()[:len(v[:10])]

    ahead = [v for v in labels if later(v)]
    if ahead:
        first = min(ahead, key=lambda v: _date_key(v, day_first))
        how = "write the dates as YYYY-MM-DD, then cw.py build --forecast-from the first of them" if "/" in first else f"cw.py build --forecast-from {first}"
        out.append({"code": "future-dates", "column": tcol, "message": f"{len(ahead)} rows are dated after today, the first {first}: if they are forecasts, draw them apart from the observations ({how}) and name the forecaster; if not, a two-digit year was read into the wrong century"})
    holes = _missing_periods(v for v in labels if v)
    if holes:
        out.append({"code": "missing-periods", "column": tcol, "message": f"no row for {', '.join(m for _, ms, _ in holes for m in ms[:3])[:80]}{' and more' if sum(len(ms) for _, ms, _ in holes) > 3 else ''}: ask why; build leaves the place empty, so a period in which nothing happened needs a row with 0"})
    groups = {}
    for i, r in enumerate(rows):
        if str(r.get(tcol) or "").strip():
            groups.setdefault(tuple(str(r.get(c, "")).strip() for c in cols if kinds.get(c) == "n"), []).append((_date_key(labels[i], day_first), i))
    for c in (c for c in cols if kinds.get(c) == "q"):
        cells = [str(r.get(c) or "").strip().replace(",", "") for r in rows]
        exps = [Decimal(v).normalize().as_tuple().exponent for v in cells if v and math.isfinite(float(v)) and float(v)]
        if not exps:
            continue
        full = [float(v) for v in cells if v]
        if len({round(b - a, 9) for a, b in zip(full, full[1:])}) == 1:
            continue  # a row number: one equal step all the way down the file
        found = []
        for pts in groups.values():
            pts = [(t, i) for t, i in sorted(pts) if cells[i] and math.isfinite(float(cells[i]))]
            if len(pts) < _MIN_RUN or len({t for t, _ in pts}) < len(pts):
                continue  # too short, or several rows per date: not one series
            vals = [float(cells[i]) for _, i in pts]
            tol = max(10.0 ** min(exps) / 2, 1e-7 * max(map(abs, vals)))
            if _counter_with_gaps(vals, tol):
                continue
            best = (0, None, None)
            for how, growth in (("on a straight line", False), ("at one constant growth rate", True)):
                runs = _filled_runs(vals, tol, growth)
                if not growth and runs == [(0, len(vals) - 1)]:
                    continue  # one line from end to end is a counter, a target or a plan
                inner = sum(b - a - 1 for a, b in runs)
                if inner > best[0]:
                    best = (inner, how, runs)
            if best[0] >= _MIN_FILLED:
                a, b = max(best[2], key=lambda r: r[1] - r[0])
                found.append((best[0], best[1], labels[pts[a][1]], labels[pts[b][1]]))
        if found:
            _, how, first, last = max(found)
            out.append({"code": "filled-in", "column": c, "message": f"{sum(f[0] for f in found)} values of '{c}' in {len(found)} series sit exactly {how} between their neighbours (longest {first} to {last}): they look interpolated or projected, not measured. Ask the source; plot the measured points only, or mark the stretch as an estimate"})
    return out


# ---------------------------------------------------------------- build
_AGG = "sum"
_Y2 = None  # --y2: a second numeric column (target, upper bound) for bullet, range-band and the like


def _combine(vals):
    """The rows of one category as one value (--agg). Empty cells are left out; all of them empty stays empty."""
    vals = [v for v in vals if v is not None]
    return (sum(vals) / len(vals) if _AGG == "mean" else sum(vals)) if vals else None


def _series_split(rows, x, y, series):
    """Group rows into series -> [(x, y)], aggregating duplicate x values within a series
    (sum by default, --agg mean|none) so a bar of sales by region sums the products."""
    out: dict[str, list] = {}
    for r in rows:
        out.setdefault(r[series] if series else "", []).append((r[x], _num(r[y])))
    if _AGG == "none":
        return out
    agg: dict[str, list] = {}
    for name, pts in out.items():
        groups: dict = {}
        for xv, yv in pts:
            groups.setdefault(xv, []).append(yv)
        agg[name] = [(xv, _combine(v)) for xv, v in groups.items()]
        if any(len(v) > 1 for v in groups.values()):
            print(f"note: duplicate {x} values aggregated by {_AGG} ({len(pts)} rows -> {len(groups)} points)", file=sys.stderr)
    return agg


def _missing_periods(labels):
    """The holes in a regular run of years, quarters, months or weeks as [(label before, [missing labels], label after)]; [] when nothing is
    missing, None when the steps are uneven. Days are left out: markets and offices rest at weekends, and nothing is missing then."""
    # harvestwright: book better-data-visualizations tier - 2026-12-30 (ch. 5, missing data)
    at, kinds = {}, set()
    for v in dict.fromkeys(str(v).strip() for v in labels):
        m = re.fullmatch(r"([12]\d{3})(?:-(?:Q([1-4])|(\d\d)(?:-(\d\d))?))?", v)
        if not m:
            return []
        year, quarter, month, day = (int(g) if g else 0 for g in m.groups())
        try:
            first = dt.date(year, month or 1, day or 1)
        except ValueError:
            return []
        kinds.add("day" if day else "month" if month else "quarter" if quarter else "year")
        at[first.toordinal() if day else year * 12 + month - 1 if month else year * 4 + quarter - 1 if quarter else year] = v
    if len(at) < 3 or len(kinds) > 1:
        return []
    kind = kinds.pop()
    write = {"year": lambda n: f"{n}", "quarter": lambda n: f"{n // 4}-Q{n % 4 + 1}", "month": lambda n: f"{n // 12}-{n % 12 + 1:02d}", "day": lambda n: dt.date.fromordinal(n).isoformat()}[kind]
    if kind == "day":
        days = [dt.date.fromordinal(n) for n in at]
        ends = all((d + dt.timedelta(1)).day == 1 for d in days)
        if ends or len({d.day for d in days}) == 1 and days[0].day < 29:  # one day in every month: count the months
            kind, at = "month", {d.year * 12 + d.month - 1: d.isoformat() for d in days}
            def write(n):
                return (dt.date((n + 1) // 12, (n + 1) % 12 + 1, 1) - dt.timedelta(1) if ends else dt.date(n // 12, n % 12 + 1, days[0].day)).isoformat()
    ns = sorted(at)
    steps = [b - a for a, b in zip(ns, ns[1:])]
    step = max(set(steps), key=lambda d: (steps.count(d), -d))
    if kind == "day" and step != 7 or len(set(steps)) == 1:
        return []
    if steps.count(step) < max(3, 2 / 3 * len(steps)) or any(d % step for d in steps):
        return None
    if any(a == b == c != step for a, b, c in zip(steps, steps[1:], steps[2:])):  # every ten years, then every year: a coarser record, not a hole
        return None
    return [(at[a], [write(n) for n in range(a + step, b, step)], at[b]) for a, b in zip(ns, ns[1:]) if b - a != step]


_BREAKS = {"line", "multi-line", "sparkline", "step", "area", "small-multiples"}  # a line per series, which can break
_SLOTS = {"column", "grouped-bar", "stacked-bar", "stacked-area", "stacked-bar-100"}  # one axis for all series
_NO_GAP = {"mermaid", "plantuml", "terminal"}  # these draw an empty value as 0 or skip it
_TIME_SCALE = {"vega-lite", "docx", "plotly", "observable-plot"}  # an axis in years, not one slot per label


def _in_time(chart, rows, x, y):
    """The rows from old to new. A table with one block per series rarely starts them all in the same year, and an axis that takes its labels
    as they come then ends with the oldest."""
    if chart not in _BREAKS | _SLOTS or a_flag("keepOrder") or not all(_is_time(r[x]) and re.match(r"[12]\d{3}|\d+/", str(r[x]).strip()) for r in rows):
        return rows
    vals = [_num(r[y]) or 0 for r in rows]
    if chart in _SLOTS and len(set(vals)) > 2 and vals in (sorted(vals), sorted(vals, reverse=True)):  # ranked by value: the best years, or codes that look like years
        return rows
    day_first = any(re.match(r"\s*(1[3-9]|[23]\d)/", r[x]) for r in rows)  # 31/12/2023; else the month leads
    out = sorted(rows, key=lambda r: _date_key(r[x].strip(), day_first))
    if list(dict.fromkeys(r[x] for r in out)) != list(dict.fromkeys(r[x] for r in rows)):
        _note(f"'{x}' was not in order of time in the file: sorted from old to new (--flag keepOrder keeps the file's order)")
        return out
    return rows


def _empty_periods(chart, target, rows, x, y, series):
    """The rows with an empty one for each period that has none, so that a line breaks where nothing was recorded and the axis keeps its scale."""
    if chart not in _BREAKS | _SLOTS or not rows:
        return rows
    groups = {}
    for r in rows:
        groups.setdefault(r[series] if series and chart in _BREAKS else "", []).append(r)
    holes = {name: _missing_periods(r[x] for r in rs) or [] for name, rs in groups.items()}
    if not any(holes.values()):
        shown = list(dict.fromkeys(str(r[x]).strip() for r in rows))
        grouped = chart == "grouped-bar" and target in ("vega-lite", "docx")
        if (target not in _TIME_SCALE or grouped) and shown == sorted(shown) and _missing_periods(shown) != []:
            _note(f"the steps of '{x}' are uneven, and {target} gives each label the same room: slopes and gaps are not to scale; {'--chart multi-line draws' if grouped else 'vega-lite, plotly and observable-plot draw'} them to scale")
        return rows
    lost = [m for h in holes.values() for _, ms, _ in h for m in ms]
    name, (before, ms, after) = next((n, h[0]) for n, h in holes.items() if h)
    say = (f"{len(lost)} period{'s' if len(lost) > 1 else ''} without a row, the first {ms[0]}" + (f" to {ms[-1]}" if len(ms) > 1 else "") + (f" ({name})" if name else ""))
    if target in _NO_GAP or chart == "stacked-area" or a_flag("dataByUrl") or a_flag("joinGaps") or len(lost) > len(rows):
        if not a_flag("joinGaps"):
            _note(f"{say}: the chart joins {before} and {after} as if nothing were missing; say so under it" + (", or use --target vega-lite" if target in _NO_GAP else ""))
        return rows
    _note(f"{say}: left empty, so {'the line breaks' if chart in _BREAKS else 'the slot stays free'}; where nothing happened add a row with 0, and --flag joinGaps draws it without the gap")
    out = list(rows)
    for name, hs in holes.items():
        for before, ms, after in hs:
            shown = list(dict.fromkeys(str(r[x]).strip() for r in out))
            down = shown.index(after) < shown.index(before)  # keepOrder, and the file runs from new to old
            for m in ms[::-1] if down else ms:
                # the axis takes its labels as they come, so the new row goes before the first of the next period
                spot, r = next((i, r) for i, r in enumerate(out) if str(r[x]).strip() == (before if down else after))
                out.insert(spot, {**dict.fromkeys(rows[0], ""), x: m, **({series: name if chart in _BREAKS else r[series]} if series else {})})
    return out


_ONE_VALUE = {"line", "multi-line", "sparkline", "step", "area", "stacked-area", "bar", "column", "grouped-bar", "stacked-bar", "stacked-bar-100",
              "diverging-bar", "lollipop", "dot", "dot-plot", "pie", "donut", "heatmap", "slope", "small-multiples", "calendar-heatmap"}  # one value per category and series: repeated rows are combined (--agg)
_EACH_ROW = {"scatter", "bubble", "connected-scatter", "strip", "beeswarm", "boxplot", "histogram", "density-2d", "hexbin"}  # every row is a mark


_FROM_ZERO = {"bar", "column", "grouped-bar", "stacked-bar", "area", "stacked-area", "step"}  # step is an area in Google Sheets and an open line elsewhere


def _zero_based(chart, groups) -> bool:
    """Whether the value axis must be told to start at 0: Excel, PowerPoint, Sheets and Chart.js pick a later start for close values, and then lengths lie."""
    vals = [v for pts in groups.values() for _, v in pts if v is not None]
    return chart in _FROM_ZERO and bool(vals) and min(vals) >= 0


def _merged(chart, rows, x, y, series):
    """The rows for a builder that passes them on: combined like everywhere else when a category repeats."""
    keys = [(r[x], r[series] if series else "") for r in rows]
    if chart not in _ONE_VALUE or _AGG == "none" or len(set(keys)) == len(keys):
        return rows
    return [{x: xv, **({series: name} if series else {}), y: v} for name, pts in _series_split(rows, x, y, series).items() for xv, v in pts]


def _note(msg):
    print(f"note: {msg}", file=sys.stderr)


_LEVEL = {"age", "price", "prices", "rating", "ratings", "score", "scores", "speed", "temp", "temperature"}  # one row's level: the sum is seldom meant
_PER_HEAD = re.compile(r"\bper (\d|capita|person|head|resident|inhabitant|household|hundred|thousand|million|sq|square|acre|mile|km)", re.I)  # not "per week", which two homes add up to, nor "per the audit"
_STOCK = {"balance", "balances", "employees", "enrollment", "enrolment", "headcount", "inventory", "members", "population", "stock", "subscribers"}  # there again next month


def _is_rate(name, values=()) -> bool:
    return bool(_name_tokens(name) & (_RATE - {"per"} | {"%", "percentile"})) or bool(_PER_HEAD.search(re.sub(r"[_\W]+", " ", str(name)))) or any(str(v).strip().endswith("%") for v in values)


def _one_whole(rows, x, y, series) -> bool:
    """Whether the rates are the parts of one whole (100% or 1), of the file or of each category or series: those do add up."""
    for key in (None, series, x):
        sums = {}
        for r in rows:
            sums.setdefault(r[key] if key else "", []).append(_num(r[y]) or 0)
        if any(all(min(v) >= 0 and abs(sum(v) - whole) <= 0.015 * whole for v in sums.values()) for whole in (1, 100)):
            return True
    return False


# harvestwright: book learning-tableau-2022-5th-edition (Milligan, ch. 4 and 5) - 2026-12-31: a quotient per row, added up over the rows, is no quotient
def _check_sum(rows, x, y, series, cols):
    """Rows of one category are added up unless --agg says otherwise. A rate does not add up, and a stock counted every month is the same stock."""
    groups = {}
    for r in rows:
        groups.setdefault((r[x], r[series] if series else ""), []).append(r)
    most = max(groups.values(), key=len, default=[])
    if len(most) < 2:
        return
    said, where = _name_tokens(y), f"{len(rows)} rows make {len(groups)} values"
    if _is_rate(y, (r[y] for r in most)) and not _one_whole(rows, x, y, series):
        raise ValueError(f"{where}, and '{y}' is a rate, which does not add up. --weight <column it is a rate of: population, orders> gives the rate of the whole, --agg mean counts every row "
                         "alike, --series or a filter keeps the rows apart; --agg sum if these do add up")
    if said & _STOCK:
        when = next((c for c in cols if c not in (x, series, y) and len({r[c] for r in most}) > 1 and all(_is_time(r[c]) for r in most)), None)
        if when:
            _note(f"'{y}' is added up over the values of '{when}', and most of it is there each time: chart one {when}, or --agg mean")
    elif (said & _LEVEL or "per" in said and not said & {"second", "minute", "hour", "day", "week", "month", "quarter", "year"}) and not re.search(r"\d", y):
        _note(f"{where} by adding up '{y}': is a sum meant? --agg mean gives the average")


def _weighted(rows, x, ys, series, weight, units=False):
    """One row per category and series with the average of each measure weighted by a column: the rate of the whole, when WEIGHT is what it is a rate of."""
    groups, left = {}, 0
    for r in rows:
        w = (_cell(r[weight]) or {}).get("v")  # reads $5, 12% and 1,000 as the measures are read
        if w is not None and w < 0:
            raise ValueError(f"--weight {weight}: {r[weight]} is negative")
        groups.setdefault((r[x], r[series] if series else ""), []).append((r, w))
    out = []
    for group in groups.values():
        row = {c: group[0][0][c] for c in (x, series) if c}  # the other columns held the first row only
        top = max((w for _, w in group if w), default=1)  # the weights as parts of the largest: huge ones do not overflow
        for y in ys:
            cells = [(c, w) for c, w in ((_cell(r[y]), w) for r, w in group)]
            left += sum(c is None or w is None for c, w in cells)
            full = [(c, w) for c, w in cells if c and w]
            unit = {(c["unit"], c["cur"]) for c, _ in full}
            if len(unit) > 1:
                raise ValueError(f"--weight: '{y}' holds more than one unit")
            digits = max((c["dec"] for c, _ in full), default=0) + (1 if units else 4)
            full_weight = math.fsum(w / top for _, w in full)
            mean = f"{math.fsum(c['v'] * (w / top / full_weight) for c, w in full):.{digits}f}" if full else ""
            row[y] = f"{full[0][0]['cur']}{mean}{full[0][0]['unit']}" if full and units else mean
        out.append(row)
    if out and not any(row[y] for row in out for y in ys):
        raise ValueError(f"--weight {weight}: no row has both a number above 0 there and a value to average")
    _note(f"{len(rows)} rows make {len(out)} values, each the average weighted by '{weight}'" + (f"; {left} cells without a value or a weight are left out" if left else ""))
    return out


def _bars(vals):
    """The bars of a histogram of rounded values as (edges, width, ticks), or None for values so fine that any width will do. Bars that do not hold
    the same number of possible values draw teeth and gaps the data do not have: whole years of age in bars of 3.3 years count 3 of them, then 4.
    ticks: the values to label when each value has a bar of its own, which then stands around it; else None."""
    # harvestwright: book wilkinson-2005-grammar-of-graphics-2e tier - 2026-12-30 (ch. 7.2.4)
    vals = sorted(v for v in vals if v is not None)
    exact = [Decimal(repr(float(v))) for v in dict.fromkeys(vals)]
    if len(exact) < 2 or not -300 < min(d.as_tuple().exponent for d in exact) or max(d.adjusted() for d in exact) > 300:
        return None
    digits = max(0, -min(d.as_tuple().exponent for d in exact))
    whole = [int(d.scaleb(digits, Context(prec=700))) for d in exact]                 # the values in units of their last digit
    grain, lo, hi = math.gcd(*(b - a for a, b in zip(whole, whole[1:]))), whole[0], whole[-1]
    if (hi - lo) // grain > 5000:
        return None
    n = len(vals)
    spread = (vals[(3 * n) // 4] - vals[n // 4]) * 10 ** digits
    want = (hi - lo) / (math.log2(n) + 1)                                            # Sturges, or Freedman and Diaconis when that is finer; 60 bars at most
    want = max(min(want, 2 * spread / n ** (1 / 3)) if spread else want, (hi - lo) / 60)
    nice = [w * 10 ** k // 10 for k in range(len(str(hi - lo)) + 2) for w in (10, 20, 25, 50) if w * 10 ** k % 10 == 0]
    fits = [w for w in nice if w % grain == 0 and w >= want / 1.5] or [grain * w for w in nice if grain * w >= want / 1.5]
    width = grain if want <= 1.5 * grain else min(fits, key=lambda w: abs(math.log(w / want)))

    def out(twice):
        return float(Decimal(twice).scaleb(-digits, Context(prec=700)) / 2)
    if width > grain:
        first, last = lo // width * width, (hi // width + 1) * width
        if hi % width == 0 and width >= 10 * grain and hi > first:                   # 100 joins 90 to 99: one value in eleven is no tooth, a bar for 100 alone looks like one
            last = hi
        return [out(2 * e) for e in range(first, last + 1, width)], out(2 * width), None
    every = next(w for w in nice if (hi - lo) // grain // w < 12)
    return [out(e) for e in range(2 * lo - grain, 2 * hi + grain + 1, 2 * grain)], out(2 * grain), [out(2 * v) for v in range(lo, hi + 1, grain) if (v // grain) % every == 0]


def _needs_series(chart):
    role = {"sankey": "target", "alluvial": "target", "heatmap": "row", "correlogram": "row", "adjacency-matrix": "target", "quadrant": "label", "bubble": "size",
            "slope": "line", "bump": "line", "small-multiples": "panel", "grouped-bar": "group", "stacked-bar-100": "part"}.get(chart)
    return f"{chart} needs --series" + (f" <{role} column>" if role else "")


def _bubbles(rows, x, y, series):
    """Rows as (x, y, size), and the largest size. The area of a bubble carries the size, so its radius grows with the square root."""
    pts = [p for p in ((_num(r[x]), _num(r[y]), _num(r[series])) for r in rows) if None not in p and p[2] > 0]
    if not pts:
        raise ValueError("bubble needs numbers in --x, --y and --series, which is the size")
    return pts, max(p[2] for p in pts)


def _mq(s) -> str:
    return '"' + str(s).replace('"', "'") + '"'


def _mixed(items) -> list:
    """The points of a scatter plot in an order that has nothing to do with their series, the same one on every run.
    Drawn series by series, the last one lies on top of all others, and the order of the file decides what a reader sees."""
    # harvestwright: book chart-bremer-2025 tier - 2026-12-30 (mini chapter IV: no colour should win by being drawn last)
    out = list(items)
    random.Random(len(out)).shuffle(out)
    return out


def _in_turns(groups, k=12) -> list:
    """(name, whether it is the first part, points): each series in k parts, one of each after the other, there and back again.
    For targets that draw one series over the other and take no colour per point."""
    parts = [(name, _mixed(pts)) for name, pts in groups.items()]
    return [(name, i == 0, pts[i::k]) for i in range(k) for name, pts in parts[::-1 if i % 2 else 1] if pts[i::k]]


def _buried(groups, one_by_one) -> None:
    """Notes on points nobody will see: many in one place, or under a later series where the target draws them one by one."""
    pts = [(i, _num(px), py) for i, g in enumerate(groups.values()) for px, py in g if _num(px) is not None and py is not None]
    if not pts:
        return
    lo = [min(p[k] for p in pts) for k in (1, 2)]
    span = [(max(p[k] for p in pts) - lo[k - 1]) or 1 for k in (1, 2)]
    place = lambda p: (int((p[1] - lo[0]) / span[0] * 100), int((p[2] - lo[1]) / span[1] * 50))  # about the size of a marker
    top = {}
    for p in pts:
        top[place(p)] = p[0]
    if len(pts) >= 100 and len(pts) >= 5 * len(top):
        _note(f"{len(pts)} points stand in about {len(top)} places, and only the top one of each shows: count them (heatmap, hexbin or density-2d), or spread them out")
    if len(groups) < 2 or not one_by_one:
        return
    share = [(sum(top[place(p)] > i for p in own) / len(own), name) for i, name in enumerate(groups) for own in [[p for p in pts if p[0] == i]] if own]
    worst, name = max(share)
    if worst >= 0.25:
        _note(f"{worst:.0%} of the points of '{name}' lie under a series that is drawn later: --target vega-lite, plotly, echarts, observable-plot and matplotlib draw the series mixed")


def _g(v) -> str:
    """A number as plain digits. Mermaid reads no exponent, and ":g" writes one from a million up (and rounds to six digits)."""
    return "0" if v is None else format(Decimal(f"{v:.15g}"), "f")


# Mermaid's own first colour stands 1.2:1 against a white page, so a single line can hardly be seen on GitHub.
# These five reach 3:1 on white and on the grey of Mermaid's dark theme; a sixth series starts again at the first.
# PlantUML draws every series in one light grey, so its charts take them too.
SERIES_COLOURS = ("#2a7ddf", "#d55e00", "#009e73", "#cc79a7", "#f31659")


# --focus: the named series in colour, all others in one grey. The three keep 10 L* apart, so they differ in greyscale too, and all reach 3:1 on white.
FOCUS_COLOURS, REST_COLOUR = ("#175b8c", "#c0531d"), "#949494"
_FOCUS_CHARTS = {"line", "multi-line", "step", "scatter", "bar", "column", "grouped-bar", "stacked-bar"}
_FOCUS, _FOCUS_NAMES = [], []


def _focus(names, given, field) -> list:
    """--focus as the names in the data: 'France', 'france' and 'France,Spain'; two at most."""
    # harvestwright: book good-charts-2023 tier - 2026-12-30 (ch. 5, isolate the main idea)
    def find(v):
        exact = [n for n in names if n.strip() == v]
        near = exact or [n for n in names if n.strip().lower() == v.lower()]
        if not exact and len(near) > 1:
            raise ValueError(f"--focus {v}: '{field}' has {' and '.join(near)}; write the one you mean as the data has it")
        return near[0] if near else None
    whole = find(given.strip())
    asked = [given.strip()] if whole else [v.strip() for v in given.split(",") if v.strip()]
    found = list(dict.fromkeys(find(v) for v in asked))
    if not asked or None in found:
        lost = [v for v in asked if find(v) is None]
        raise ValueError(f"--focus {', '.join(lost) or repr(given)}: not in '{field}' ({', '.join(names[:12])}{', ...' if len(names) > 12 else ''})")
    if len(found) > 2:
        raise ValueError("--focus takes one name or two: when everything stands out, nothing does")
    if len(found) == len(names):
        raise ValueError(f"--focus names everything in '{field}': leave it out, or name the one the chart is about")
    return found


def _focus_colour(name) -> str:
    return FOCUS_COLOURS[_FOCUS.index(name)] if name in _FOCUS else REST_COLOUR


def _rest(names, field) -> str:
    """The key's entry for the grey marks: the name when there is one, else how many."""
    rest = [n for n in names if n not in _FOCUS]
    return rest[0] if len(rest) == 1 else f"other {field} ({len(rest)})"


def _vl_focus(spec, rows, x, series, chart, names):
    """names: the value in the rows, a number by now where the text was one -> the text of the file."""
    enc, field = spec["encoding"], series or x
    if any(isinstance(e, dict) and e.get("field") == field and e.get("type") == "temporal" for e in enc.values()):
        for r in rows:
            r["_label"] = r[field]  # Vega turns the dates of the axis into Date objects, and no colour would find its year
        field = "_label"
    vals = list(names)
    rest = next(v for v in vals if names[v] not in _FOCUS)
    first = json.dumps(_rest(_FOCUS_NAMES, series or x))
    enc["color"] = {"field": field, "type": "nominal", "scale": {"domain": vals, "range": [_focus_colour(names[v]) for v in vals]},
                    "legend": {"values": [*(v for f in _FOCUS for v in vals if names[v] == f), rest], "labelExpr": f"datum.value === {json.dumps(rest)} ? {first} : datum.label"} if series else None}
    inside = " || ".join(f"datum[{json.dumps(field)}] === {json.dumps(v)}" for v in vals if names[v] in _FOCUS)
    if chart in ("line", "multi-line", "step"):  # the coloured line is thicker and lies on top
        places = list(dict.fromkeys(r[x] for r in rows)) if "sort" in enc["x"] else []
        if len(places) <= 500:  # Vega fails on a list of thousands; there the line keeps its place among the others
            enc["x"].update({"sort": places} if places else {})
            rows.sort(key=lambda r: names[r[field]] in _FOCUS)
        enc["strokeWidth"] = {"condition": {"test": inside, "value": 3}, "value": 1.25}
    elif chart == "scatter":
        rows.sort(key=lambda r: names[r[field]] in _FOCUS)
    elif series and "xOffset" not in enc:  # a bar or column with a series is a stack too
        spec["mark"] = {"type": "bar", "stroke": "white", "strokeWidth": 1}  # grey beside grey would be one block
        spec["transform"] = [{"calculate": f"{inside} ? 0 : 1", "as": "_rest"}]  # on the axis, where its heights can be compared
        enc["order"] = {"field": "_rest", "type": "quantitative"}


def _mt(s) -> str:
    """The title of a pie, quadrant or radar: the bare rest of the line. Quotes would be drawn, and %% would end it."""
    return " ".join(str(s).split()).replace("%%", "%")


def _mcsv(s) -> str:
    """A sankey name, quoted as in CSV when it holds a comma or a quote."""
    s = " ".join(str(s).split())
    return '"' + s.replace('"', '""') + '"' if re.search(r'[,"]', s) else s


def _minit(cfg) -> str:
    return "%%{init: " + json.dumps(cfg) + "}%%"


def build_mermaid(chart, rows, x, y, series, title):
    t = title or f"{y} by {x}"

    gaps = 0

    def cells(vals):
        nonlocal gaps
        gaps += sum(v is None for v in vals)
        return ", ".join(_g(v) for v in vals)

    def block(lines):
        if gaps:
            _note(f"{gaps} missing value{'s' * (gaps > 1)} written as 0, since Mermaid draws no gap: drop or fill the rows, or use --target vega-lite")
        return "```mermaid\n" + "\n".join(lines) + "\n```\n"

    if chart in ("line", "bar", "column", "area", "multi-line", "grouped-bar", "step"):
        kind = "line" if chart in ("line", "multi-line", "area", "step") else "bar"
        groups = _series_split(rows, x, y, series)
        xs = list(dict.fromkeys(r[x] for r in rows))
        named = len(groups) > 1 or a_flag("namedSeries")  # the names draw a legend from Mermaid 11.17 on; older ones read them and draw none
        cfg = {"themeVariables": {"xyChart": {"plotColorPalette": ",".join(SERIES_COLOURS)}}}
        if kind == "bar" and a_flag("showData"):
            cfg["xyChart"] = {"showDataLabel": True}
        lines = [_minit(cfg), "xychart" if a_flag("namedSeries") else "xychart-beta", f"    title {_mq(t)}",
                 "    x-axis [" + ", ".join(_mq(v) for v in xs) + "]", f"    y-axis {_mq(y)}"]
        vals = [v for pts in groups.values() for _, v in pts if v is not None]
        if kind == "bar" and vals and min(vals) < 0:
            _note("Mermaid before 13 (GitHub included) draws a negative bar up from the bottom, like a positive one: use --target vega-lite")
        if kind == "bar" and len(groups) > 1:
            _note("Mermaid draws the bars of several series over each other: use --target vega-lite for bars side by side")
        elif len(groups) > len(SERIES_COLOURS):
            _note(f"{len(groups)} series share {len(SERIES_COLOURS)} colours: draw fewer, or use --target vega-lite")
        if kind == "bar" and vals and min(vals) >= 0:
            lines[-1] += f" 0 --> {_g(_nice_max(vals))}"  # xychart autoscale truncates the baseline; bars need zero
        for name, pts in groups.items():
            d = dict(pts)
            label = f" {_mq(name or y)}" if named else ""
            lines.append(f"    {kind}{label} [" + cells([d.get(v) for v in xs]) + "]")
        return block(lines)
    if chart in ("pie", "donut"):
        lines = [_minit({"pie": {"donutHole": 0.5}})] if chart == "donut" else []  # Mermaid 11.16+; an older one draws the plain pie
        lines += ["pie" + (" showData" if a_flag("showData") else ""), f"    title {_mt(t)}"]
        for name, v in _series_split(rows, x, y, None).get("", []):  # Mermaid keeps only the first of two slices with one name
            lines.append(f"    {_mq(name)} : {cells([v])}")
        return block(lines)
    if chart in ("sankey", "alluvial"):
        lines = ["sankey-beta", ""]
        for r in rows:
            lines.append(f"{_mcsv(r[x])},{_mcsv(r[series])},{cells([_num(r[y])])}")
        return block(lines)
    if chart == "quadrant":
        lines = ["quadrantChart", f"    title {_mt(t)}", f"    x-axis {_mq(x)}", f"    y-axis {_mq(y)}"]
        for r in rows:
            at = _num(r[x]), _num(r[y])
            if not all(v is not None and 0 <= v <= 1 for v in at):
                raise ValueError(f"mermaid places quadrant points from 0 to 1 on both axes, and '{r[series]}' is at {r[x]}, {r[y]}: scale the columns first")
            lines.append(f"    {_mq(r[series])}: [{_g(at[0])}, {_g(at[1])}]")
        return block(lines)
    if chart == "radar":
        groups = _series_split(rows, x, y, series)
        axes = list(dict.fromkeys(r[x] for r in rows))
        lines = ["radar-beta", f"    title {_mt(t)}",
                 "    axis " + ", ".join(f"a{i}[{_mq(v)}]" for i, v in enumerate(axes))]
        for name, pts in groups.items():
            d = dict(pts)
            ident = re.sub(r"[^a-zA-Z0-9]", "", name or "v") or "v"
            lines.append(f"    curve {ident}[{_mq(name or y)}]{{" + cells([d.get(v) for v in axes]) + "}")
        return block(lines)
    raise ValueError(f"mermaid has no recipe for '{chart}'; use an image target (cw.py show {chart} --section build)")


VL_MARKS = {"line": "line", "multi-line": "line", "bar": "bar", "column": "bar", "grouped-bar": "bar", "stacked-bar": "bar",
            "area": "area", "stacked-area": "area", "scatter": "point", "bubble": "circle", "heatmap": "rect", "histogram": "bar",
            "boxplot": "boxplot", "pie": "arc", "donut": "arc", "strip": "tick", "dot": "point", "lollipop": "point", "step": "line"}


VL_COMPOSED = ("dumbbell", "slope", "waterfall", "calendar-heatmap", "diverging-bar", "stacked-bar-100", "small-multiples", "bullet", "range-band", "connected-scatter", "bump")


def _has_order(rows, f) -> bool:
    """Labels with an order of their own that is not the alphabet's: months, weekdays, Week 2 before Week 10, 5-9 before 10-14."""
    vals = [str(r[f]) for r in rows]
    return all(_ORDERED_LABEL.match(v) for v in vals) and not all(_num(v) is not None for v in vals)


def _vl_cat(rows, f):
    """A category channel. Vega-Lite sorts A to Z, which puts April before January, so labels with an order keep the file's."""
    return {"field": f, "type": "nominal", **({"sort": None} if _has_order(rows, f) else {})}


def _vl_x(rows, f):
    """The x channel by what the labels are: a time scale for dates, a number scale for numbers, else a category."""
    vals = [str(r[f]).strip() for r in rows]
    if all(_is_date(v) for v in vals):
        ch = {"field": f, "type": "temporal"}
        if all(re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", v) for v in vals):
            ch["scale"] = {"type": "utc"}  # ISO dates parse as UTC; a local scale shifts them by a day. A time of day or 1/31/2026 parses as local
        for shape, step, fmt in ((r"\d{4}", "year", "%Y"), (r"\d{4}-\d{2}(-01)?", "month", "%b %Y")):
            if all(re.fullmatch(shape, v) for v in vals):
                ch["axis"] = {"tickCount": step, "format": fmt}  # one tick per step of the data, not fortnightly defaults
        return ch
    return {"field": f, "type": "quantitative"} if all(_num(v) is not None for v in vals) else _vl_cat(rows, f)


def _vl_composed(chart, rows, x, y, series, base, combine):
    """Layer and transform recipes. Column roles per chart:
    dumbbell: x=category, y=value, series=the two ends (before/after)
    slope: x=period (two values), y=value, series=entity
    waterfall: x=step label, y=signed change (running total computed in the spec)
    calendar-heatmap: x=date, y=value
    diverging-bar: x=category, y=signed value
    stacked-bar-100: x=category, y=value, series=part
    small-multiples: x=time or category, y=value, series=panel
    bullet: x=measure name, y=actual, --y2 target (optional series=qualitative band column)
    range-band: x=time, y=lower, --y2 upper, optional series=centre line column
    connected-scatter: x=first measure, y=second measure, series=time or order label
    bump: x=period, y=rank (1 = top), series=entity"""
    q = {**({} if chart == "diverging-bar" else combine), "field": y, "type": "quantitative"}  # diverging bars stack to the same sum
    n = _vl_cat(rows, x)
    yq = json.dumps(y)
    if chart == "dumbbell":
        if _Y2:  # wide form: fold the two value columns into (end, value) pairs inside the spec
            base["transform"] = [{"fold": [y, _Y2], "as": ["end", "value"]}]
            q = {"field": "value", "type": "quantitative"}; series = "end"
        base["encoding"] = {"y": {**n, "sort": "-x"}, "x": {**q, "title": y if not _Y2 else f"{y} to {_Y2}"}}
        base["layer"] = [{"mark": "rule", "encoding": {"x": {**q, "aggregate": "min"}, "x2": {"field": q["field"], "aggregate": "max"}}},
                         {"mark": {"type": "point", "filled": True, "size": 90}, "encoding": {"color": {"field": series, "type": "nominal"}}}]
    elif chart == "slope":
        last = rows[-1][x]
        base["encoding"] = {"x": {**n, "sort": None, "axis": {"labelAngle": 0}}, "y": {**q, "scale": {"zero": False}}, "color": {"field": series, "type": "nominal", "legend": None}}
        base["layer"] = [{"mark": {"type": "line", "point": True}},
                         {"mark": {"type": "text", "align": "left", "dx": 6}, "transform": [{"filter": {"field": x, "equal": last}}], "encoding": {"text": {"field": series}}}]
        base["width"] = 300
    elif chart == "waterfall":
        base["transform"] = [{"window": [{"op": "sum", "field": y, "as": "end"}]}, {"calculate": f"datum.end - datum[{yq}]", "as": "start"},
                             {"calculate": f"datum[{yq}] < 0 ? 'decrease' : 'increase'", "as": "dir"}]
        base["encoding"] = {"x": {**n, "sort": None, "axis": {"labelAngle": 0}}, "y": {"field": "start", "type": "quantitative", "title": y}, "y2": {"field": "end"},
                            "color": {"field": "dir", "type": "nominal", "scale": {"domain": ["increase", "decrease"], "range": ["#2a78d6", "#e34948"]}, "legend": None}}
        base["mark"] = "bar"
    elif chart == "calendar-heatmap":
        base["mark"] = "rect"
        utc = "utc" if all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r[x]).strip()) for r in rows) else ""  # ISO days are midnight UTC: read as local time they fall on the day before in America
        base["encoding"] = {"x": {"field": x, "type": "ordinal", "timeUnit": utc + "week", "title": "week"}, "y": {"field": x, "type": "ordinal", "timeUnit": utc + "day", "title": None},
                            "color": {**q, "scale": {"scheme": "greens"}}, "tooltip": [{"field": x, "type": "temporal"}, q]}
        base["height"] = 140
    elif chart == "diverging-bar":
        base["mark"] = "bar"
        base["transform"] = [{"calculate": f"datum[{yq}] < 0 ? 'negative' : 'positive'", "as": "sign"}]
        base["encoding"] = {"y": {**n, "sort": "-x" if re.search(r"""[.\[\]\\'"]""", y) is None else [r[x] for r in sorted(_merged("bar", rows, x, y, None), key=lambda r: -(_num(r[y]) or 0))]}, "x": q, "color": {"field": "sign", "type": "nominal", "scale": {"domain": ["positive", "negative"], "range": ["#2a78d6", "#e34948"]}, "legend": None}}
    elif chart == "stacked-bar-100":
        base["mark"] = "bar"
        base["encoding"] = {"x": {**n, "axis": {"labelAngle": 0}}, "y": {**q, "stack": "normalize", "axis": {"format": "%"}}, "color": {"field": series, "type": "nominal"}}
    elif chart == "bullet":
        if not _Y2:
            raise ValueError("bullet needs --y2 <target column>")
        base["encoding"] = {"y": {**n, "axis": {"title": None}}}
        base["layer"] = [{"mark": {"type": "bar", "size": 14, "color": "#2a78d6"}, "encoding": {"x": {**q, "title": y}}},
                         {"mark": {"type": "tick", "thickness": 3, "size": 26, "color": "#222"}, "encoding": {"x": {"field": _Y2, "type": "quantitative"}}}]
        if series:
            base["layer"].insert(0, {"mark": {"type": "bar", "size": 26, "color": "#d9d9d9"}, "encoding": {"x": {"field": series, "type": "quantitative"}}})
        base["height"] = max(60, 28 * len({r[x] for r in rows}))
    elif chart == "range-band":
        if not _Y2:
            raise ValueError("range-band needs --y2 <upper column> (--y is the lower)")
        xe = _vl_x(rows, x)
        if xe["type"] == "nominal":
            xe["sort"] = None
        base["encoding"] = {"x": xe}
        base["layer"] = [{"mark": {"type": "area", "opacity": 0.3}, "encoding": {"y": {**q, "title": f"{y} to {_Y2}", "scale": {"zero": False}}, "y2": {"field": _Y2}}}]
        if series:
            base["layer"].append({"mark": "line", "encoding": {"y": {"field": series, "type": "quantitative"}}})
    elif chart == "connected-scatter":
        if not series:
            raise ValueError("connected-scatter needs --series <time or order column> for the path order and labels")
        base["encoding"] = {"x": {"field": x, "type": "quantitative", "scale": {"zero": False}}, "y": {**q, "scale": {"zero": False}}, "order": {"field": series}}
        base["layer"] = [{"mark": {"type": "line", "color": "#2a78d6"}}, {"mark": {"type": "point", "filled": True, "size": 60, "color": "#2a78d6"}},
                         {"mark": {"type": "text", "align": "left", "dx": 7, "dy": -4}, "encoding": {"text": {"field": series}}}]
    elif chart == "bump":
        if not series:
            raise ValueError("bump needs --series <entity column>; --y is the rank (1 = top)")
        top = max(_num(r[y]) or 0 for r in rows)
        base["encoding"] = {"x": {**n, "sort": None, "axis": {"labelAngle": 0}}, "y": {**q, "scale": {"domain": [0.5, top + 0.5], "reverse": True, "nice": False}, "axis": {"tickMinStep": 1, "values": list(range(1, int(top) + 1))}, "title": "rank"},
                            "color": {"field": series, "type": "nominal", "legend": None}}
        last = rows[-1][x]
        base["layer"] = [{"mark": {"type": "line", "point": True, "interpolate": "monotone", "strokeWidth": 3}},
                         {"mark": {"type": "text", "align": "left", "dx": 8}, "transform": [{"filter": {"field": x, "equal": last}}], "encoding": {"text": {"field": series}}}]
    elif chart == "small-multiples":
        xe = _vl_x(rows, x) if all(_is_date(r[x]) for r in rows) else _vl_cat(rows, x)
        xe.pop("axis", None)  # a panel is too narrow for a tick per month
        xk = xe["type"]
        base.pop("width"); base.pop("height")
        base["facet"], base["columns"] = {"field": series, "type": "nominal", "title": None}, 3
        by_value = {"field": y, "op": "mean", "order": "descending"}
        if not all(_ORDERED_LABEL.match(str(r[series])) or _is_time(r[series]) for r in rows):
            base["facet"]["sort"] = by_value  # Vega-Lite's own default is alphabetical (Few 2012 p. 264-266)
        elif _has_order(rows, series) and (names := list(dict.fromkeys(r[series] for r in rows))) != sorted(names):
            base["facet"]["sort"] = names  # written out: null still sorts panels A to Z
        if xk == "nominal" and all(_ORDERED_LABEL.match(str(r[x])) for r in rows):
            xe["type"] = "ordinal"  # Q1, 18-24, Jan: ordered labels may be joined by a line
        cats = xe["type"] == "nominal"  # unordered categories get bars, never a joining line (Knaflic et al. 2024 ch. 2)
        if cats:
            xe["sort"] = by_value
        base["spec"] = {"mark": "bar" if cats else {"type": "line", "point": len(rows) <= 60}, "width": 180, "height": 120,
                        "encoding": {"x": xe, "y": q if cats else {**q, "scale": {"zero": False}}}}
    return base


def build_vega_lite(chart, rows, x, y, series, title, data_path):
    chart = {"dot-plot": "dot"}.get(chart, chart)  # the kb slug is dot-plot; "dot" stays as the short form
    if chart not in VL_MARKS and chart not in VL_COMPOSED:
        raise ValueError(f"vega-lite has no recipe for '{chart}'")
    merged = _merged(chart, rows, x, y, series)
    combine = {"aggregate": _AGG} if a_flag("dataByUrl") and merged is not rows else {}  # the file keeps its rows, so the chart combines them
    if not a_flag("dataByUrl"):
        rows = merged
    xe = _vl_x(rows, x)
    xk = xe["type"]
    spec = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "title": title or f"{y} by {x}",
            "data": {"url": Path(data_path).name} if a_flag("dataByUrl") else {"values": rows},
            "mark": VL_MARKS.get(chart, "bar"), "width": "container" if a_flag("container") else 600, "height": 320, "encoding": {}}
    texts = [r[series or x] for r in rows] if _FOCUS else []
    for r in rows:  # numbers as numbers so Vega-Lite does not treat them as strings
        for k in (x, y, series, _Y2):
            if k and _num(r.get(k)) is not None and not _is_time(r.get(k)):
                r[k] = _num(r[k])
            elif k and k in (y, _Y2) and str(r.get(k)).strip().lower() in _NO_VALUE:
                r[k] = None  # Vega-Lite reads an empty text as 0 and drops the line to it; null leaves a gap
    if chart in VL_COMPOSED:
        if chart in ("slope", "stacked-bar-100", "small-multiples") and not series:
            raise ValueError(_needs_series(chart))
        if chart == "dumbbell" and not series and not _Y2:
            raise ValueError("dumbbell needs --series <column with the two ends>, or --y2 <column of second values>")
        spec.pop("encoding"); spec.pop("mark")
        return json.dumps(_vl_names(_vl_source(_vl_composed(chart, rows, x, y, series, spec, combine)), (x, y, series, _Y2)), indent=1, ensure_ascii=False) + "\n"
    if (_FORECAST_FROM or _HIGHLIGHT or _PARTIAL_FROM) and chart not in ("line", "multi-line", "step"):
        raise ValueError("--forecast-from and --highlight-latest apply to line, multi-line and step")
    if (_FORECAST_FROM or _HIGHLIGHT or _PARTIAL_FROM) and a_flag("dataByUrl"):
        raise ValueError("--forecast-from and --highlight-latest need inline data (drop --flag dataByUrl)")
    if _FOCUS and a_flag("dataByUrl"):
        raise ValueError("--focus needs inline data (drop --flag dataByUrl)")
    if chart in ("pie", "donut"):
        spec["mark"] = {"type": "arc", "innerRadius": 60} if chart == "donut" else "arc"
        spec["encoding"] = {"theta": {**combine, "field": y, "type": "quantitative"}, "color": {"field": x, "type": "nominal"}}
        spec.pop("width"); spec.pop("height")
    elif chart == "histogram":
        vals = [v for v in (_num(r[y]) for r in rows) if v is not None]
        bars = _bars(vals)
        spec["encoding"] = {"x": {"field": y, "type": "quantitative", "bin": True}, "y": {"aggregate": "count"}}
        if bars:
            edges, width, ticks = bars
            put = [math.floor((min(v, edges[-1] - width) - edges[0]) / width + 1e-14) for v in vals]  # as Vega does it, the last bar included
            if put != [min(bisect.bisect_right(edges, v), len(edges) - 1) - 1 for v in vals]:
                edges = [edges[0] - width * 1e-6, edges[-1] + width * 1e-6]  # 0.3 / 0.1 is a little less than 3, and the value goes one bar down
            spec["encoding"]["x"].update(bin={"extent": [edges[0], edges[-1]], "step": width, "nice": False}, **({"axis": {"values": ticks}} if ticks else {}))
    elif chart == "heatmap":
        spec["encoding"] = {"x": _vl_cat(rows, x), "y": _vl_cat(rows, series),
                            "color": {**combine, "field": y, "type": "quantitative", "scale": {"scheme": "blues"}}}
    elif chart == "boxplot":
        spec["encoding"] = {"x": _vl_cat(rows, x), "y": {"field": y, "type": "quantitative"}}
        if series:
            spec["encoding"].update(xOffset=_vl_cat(rows, series), color=_vl_cat(rows, series))
    else:
        if chart == "bubble":
            _bubbles(rows, x, y, series)  # three columns of numbers, or a note that says so
        horizontal = chart in ("bar", "lollipop", "dot") and xk == "nominal" and len(rows) > 6
        ordered = "sort" in xe
        if (chart == "bar" or (chart == "column" and not ordered)) and xk == "nominal" and not series:
            xe["sort"] = "-x" if horizontal else "-y"  # the bar is the ranking chart (kb/charts/bar.md): sort by value
        elif xk == "nominal" and chart in ("line", "multi-line", "step", "area", "stacked-area"):
            xe["sort"] = None  # a line runs in the order of the file
        if xk == "nominal" and len(rows) <= 12:
            xe["axis"] = {"labelAngle": 0}  # short category lists read better unrotated
        ye = {**combine, "field": y, "type": "quantitative"}
        if chart in ("line", "multi-line", "step"):
            ye["scale"] = {"zero": False}  # lines need not start at zero (kb/charts/line.md); bars keep zero
        if chart == "step":
            spec["mark"] = {"type": "line", "interpolate": "step-after"}
        if chart in ("line", "multi-line", "area", "stacked-area"):
            spec["mark"] = {"type": spec["mark"], "point": len(rows) <= 40}
        if horizontal:
            xe["sort"] = "-x"
            spec["encoding"] = {"y": xe, "x": ye}
        else:
            spec["encoding"] = {"x": xe, "y": ye}
        if series:
            spec["encoding"]["color"] = {"field": series, "type": "nominal"}
            if chart == "grouped-bar":
                spec["encoding"]["color"] = _vl_cat(rows, series)
                spec["encoding"]["xOffset"] = _vl_cat(rows, series)
                if xk == "temporal":  # an offset does nothing on a time scale: the bars would stand on top of each other
                    fmt = (xe.get("axis") or {}).get("format")
                    places = list(dict.fromkeys(r[x] for r in rows))  # written out: Vega-Lite drops a period whose rows hold no number
                    if a_flag("dataByUrl"):
                        spec["data"]["format"] = {"type": "csv", "parse": {x: "string"}}  # else 2020 is read as a number, which is no label of this axis
                    spec["encoding"]["x"] = {"field": x, "type": "ordinal", "sort": None, **({"scale": {"domain": places}} if len(places) <= 500 else {}), **({"axis": {"labelExpr": f"utcFormat(toDate(datum.value), '{fmt}')"}} if fmt else {})}
            if chart == "bubble":
                spec["encoding"]["size"] = {"field": series, "type": "quantitative"}
                spec["encoding"].pop("color")
        if chart == "lollipop":
            enc = spec.pop("encoding"); spec.pop("mark")
            vk, v2 = ("x", "x2") if horizontal else ("y", "y2")
            spec["layer"] = [{"mark": "rule", "encoding": {**enc, v2: {"datum": 0}}},
                             {"mark": {"type": "point", "filled": True, "size": 80}, "encoding": enc}]
    if chart == "scatter" and series and "sort" in spec["encoding"]["x"] and not a_flag("dataByUrl"):
        spec["encoding"]["x"]["sort"] = list(dict.fromkeys(r[x] for r in rows))  # the points change places below, April stays before January
    if _FOCUS:
        names = {r[series or x]: v for r, v in sorted(zip(rows, texts), key=lambda p: p[1] in _FOCUS)}  # 1 and 1.0 are one number: the named one counts
        _vl_focus(spec, rows, x, series, chart, dict(sorted(names.items(), key=lambda p: _FOCUS_NAMES.index(p[1]))))
    elif chart == "scatter" and series and not a_flag("dataByUrl"):
        rows[:] = _mixed(rows)
    if _LOG_Y and chart in ("line", "multi-line", "step", "scatter"):
        ye = spec["encoding"]["y"]
        ye["scale"] = {"type": "log"}  # log needs no zero; says so in the title (lint log-axis-unexplained)
        ye["title"] = f"{y} (log scale, each gridline 10 times the last)"
    if _FORECAST_FROM:
        _vl_forecast(spec, rows, x, series)
    elif _PARTIAL_FROM:
        _vl_forecast(spec, rows, x, series, cut=_PARTIAL_FROM, labels=("complete", "partial"))
    if _HIGHLIGHT:
        _vl_highlight_latest(spec, rows, x, y, series)
    return json.dumps(_vl_names(_vl_source(spec), (x, y, series, _Y2)), indent=1, ensure_ascii=False) + "\n"


_SOURCE = _FORECAST_FROM = _PARTIAL_FROM = None
_HIGHLIGHT = _LOG_Y = False


def _x_after(v, cut) -> bool:
    a, b = _num(v), _num(cut)
    return a >= b if a is not None and b is not None else str(v) >= str(cut)


def _vl_names(node, names):
    """Vega-Lite reads a dot or a bracket in a field name as a path into the row: a column Sepal.Length was looked up as Length in Sepal, and
    the chart came out empty. A backslash before the sign makes it part of the name again; the rows themselves keep their names."""
    if isinstance(node, list):
        return [_vl_names(n, names) for n in node]
    if not isinstance(node, dict):
        return node
    def esc(v):
        return [esc(n) for n in v] if isinstance(v, list) else re.sub(r"""([.\[\]\\'"])""", r"\\\1", v) if v in names else v
    out = {k: esc(v) if k in ("field", "groupby", "fold") and isinstance(v, (str, list)) else v if k == "data" else _vl_names(v, names) for k, v in node.items()}
    if "type" in node and out.get("field") != node.get("field") and not {"title", "aggregate", "bin"} & set(node):
        out["title"] = node["field"]  # the axis would show the backslash
    return out


def _vl_source(spec):
    """--source: 'Source: X' as subtitle, inside the image (Engebretsen and Kennedy 2020 ch. 11)."""
    if _SOURCE:
        t = spec.get("title")
        t = t if isinstance(t, dict) else {"text": t or ""}
        t["subtitle"] = _SOURCE if re.match(r"(?i)source", _SOURCE) else f"Source: {_SOURCE}"
        spec["title"] = t
    return spec


def _vl_forecast(spec, rows, x, series, cut=None, labels=("actual", "forecast")):
    """--forecast-from: rows at or after the cut are forecast, drawn dashed; the last actual point is repeated so the
    two segments join (Knaflic et al. 2024 ch. 7). --partial-from reuses it for an incomplete last period (data cut
    mid-year), labelled 'partial' so the dip is not read as a fall."""
    cut = cut or _FORECAST_FROM
    a0, f0 = labels
    ph = "phase" if all("phase" not in r for r in rows) else "_phase"
    out, last = [], {}
    for r in rows:
        r = dict(r, **{ph: f0 if _x_after(r[x], cut) else a0})
        out.append(r)
        if r[ph] == a0:
            k = r.get(series) if series else None
            if k not in last or _x_after(r[x], last[k][x]):
                last[k] = r
    out += [dict(r, **{ph: f0}) for r in last.values()]
    spec["data"] = {"values": out}
    spec["encoding"]["strokeDash"] = {"field": ph, "type": "nominal", "title": None,
                                      "scale": {"domain": [a0, f0], "range": [[1, 0], [5, 4]]}}


def _vl_highlight_latest(spec, rows, x, y, series):
    """--highlight-latest: a dot and value label on the newest point of each series only (Knaflic et al. 2024 ch. 15)."""
    last = {}
    for r in rows:
        k = r.get(series) if series else None
        if k not in last or _x_after(r[x], last[k][x]):
            last[k] = r
    m = spec.pop("mark")
    base = {"mark": {**m, "point": False} if isinstance(m, dict) else m, "encoding": spec.pop("encoding")}
    pos = {k: v for k, v in base["encoding"].items() if k in ("x", "y", "color")}
    pts = {"values": list(last.values())}
    spec["layer"] = [base, {"data": pts, "mark": {"type": "point", "filled": True, "size": 70}, "encoding": pos},
                     {"data": pts, "mark": {"type": "text", "align": "left", "dx": 7},
                      "encoding": {**pos, "text": {"field": y, "type": "quantitative"}}}]


def _two_ends(rows, x, y, series):
    """Dumbbell inputs: wide form (--y2 second value) or long form (--series with exactly two values).
    Returns (categories, first values, second values, (name1, name2))."""
    if _Y2:
        return [r[x] for r in rows], [_num(r[y]) for r in rows], [_num(r[_Y2]) for r in rows], (y, _Y2)
    if not series:
        raise ValueError("dumbbell needs --y2 <second value column> or --series <column with two ends>")
    ends = list(dict.fromkeys(r[series] for r in rows))
    if len(ends) != 2:
        raise ValueError(f"dumbbell --series must have exactly two values, got {ends}")
    d = {(r[x], r[series]): _num(r[y]) for r in rows}
    cats = list(dict.fromkeys(r[x] for r in rows))
    return cats, [d.get((c, ends[0])) for c in cats], [d.get((c, ends[1])) for c in cats], (ends[0], ends[1])


_PLOTLY_COLOURS = ("#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf")  # those of Plotly.js


def build_plotly(chart, rows, x, y, series, title):
    if chart == "heatmap":
        rows = _merged(chart, rows, x, y, series)
    groups = _series_split(rows, x, y, None if chart in ("pie", "donut") else series)
    traces = []
    kind = {"line": "scatter", "multi-line": "scatter", "area": "scatter", "stacked-area": "scatter", "scatter": "scatter",
            "bar": "bar", "column": "bar", "grouped-bar": "bar", "stacked-bar": "bar", "pie": "pie", "donut": "pie",
            "histogram": "histogram", "boxplot": "box", "heatmap": "heatmap", "bubble": "scatter", "step": "scatter"}.get(chart)
    layout = {"title": {"text": title or f"{y} by {x}"}, "xaxis": {"title": {"text": x}}, "yaxis": {"title": {"text": y}},
              "template": "plotly_white", "margin": {"t": 50, "r": 20}}
    text = all(_num(r[x]) is None for r in rows) and not all(_is_date(r[x]) for r in rows)
    layout["yaxis" if chart in ("dumbbell", "bullet") else "xaxis"].update({"type": "category"} if text else {})  # Plotly takes "10-11" for November 2010
    if chart == "waterfall":  # x=step, y=signed change; Plotly has a native waterfall trace
        traces.append({"type": "waterfall", "x": [r[x] for r in rows], "y": [_num(r[y]) for r in rows], "connector": {"line": {"color": "#999"}},
                       "increasing": {"marker": {"color": "#2a78d6"}}, "decreasing": {"marker": {"color": "#e34948"}}, "totals": {"marker": {"color": "#555"}}})
        return json.dumps({"data": traces, "layout": layout}, indent=1, ensure_ascii=False) + "\n"
    if chart == "dumbbell":  # x=category, y=value, --y2 second value (wide) or --series with two ends (long)
        cats, a, b, names = _two_ends(rows, x, y, series)
        for c, v1, v2 in zip(cats, a, b):
            traces.append({"type": "scatter", "mode": "lines", "x": [v1, v2], "y": [c, c], "line": {"color": "#bbb", "width": 3}, "showlegend": False, "hoverinfo": "skip"})
        traces.append({"type": "scatter", "mode": "markers", "name": names[0], "x": a, "y": cats, "marker": {"size": 11, "color": "#2a78d6"}})
        traces.append({"type": "scatter", "mode": "markers", "name": names[1], "x": b, "y": cats, "marker": {"size": 11, "color": "#e34948"}})
        layout["xaxis"]["title"]["text"] = y; layout["yaxis"]["title"]["text"] = x; layout["yaxis"]["autorange"] = "reversed"
        return json.dumps({"data": traces, "layout": layout}, indent=1, ensure_ascii=False) + "\n"
    if chart == "bullet":  # x=measure name, y=actual, --y2 target, optional --series poor band
        if not _Y2:
            raise ValueError("bullet needs --y2 <target column>")
        cats = [r[x] for r in rows]
        if series:
            traces.append({"type": "bar", "orientation": "h", "name": series, "y": cats, "x": [_num(r[series]) for r in rows], "marker": {"color": "#d9d9d9"}, "width": 0.8})
        traces.append({"type": "bar", "orientation": "h", "name": y, "y": cats, "x": [_num(r[y]) for r in rows], "marker": {"color": "#2a78d6"}, "width": 0.4})
        traces.append({"type": "scatter", "mode": "markers", "name": _Y2, "y": cats, "x": [_num(r[_Y2]) for r in rows], "marker": {"symbol": "line-ns", "size": 22, "line": {"width": 3, "color": "#222"}}})
        layout["barmode"] = "overlay"; layout["xaxis"]["title"]["text"] = y; layout["yaxis"]["title"]["text"] = None; layout["yaxis"]["autorange"] = "reversed"
        return json.dumps({"data": traces, "layout": layout}, indent=1, ensure_ascii=False) + "\n"
    if not kind:
        raise ValueError(f"plotly has no recipe for '{chart}'")
    if kind == "pie":
        slices = groups.get("", [])
        traces.append({"type": "pie", "labels": [name for name, _ in slices], "values": [v for _, v in slices],
                       "hole": 0.5 if chart == "donut" else 0, "sort": False, "textinfo": "label+percent"})
        layout.pop("xaxis"); layout.pop("yaxis")
    elif kind == "histogram":
        traces.append({"type": "histogram", "x": [_num(r[y]) for r in rows]})
        layout["xaxis"], layout["yaxis"] = {"title": {"text": y}}, {"title": {"text": "count"}}
    elif kind == "heatmap":
        xs = list(dict.fromkeys(r[x] for r in rows)); ys = list(dict.fromkeys(r[series] for r in rows))
        z = [[next((_num(r[y]) for r in rows if r[x] == xv and r[series] == yv), None) for xv in xs] for yv in ys]
        traces.append({"type": "heatmap", "x": xs, "y": ys, "z": z, "colorscale": "Blues", "reversescale": True})  # Plotly.js runs its Blues from dark to light
        layout["yaxis"] = {"title": {"text": series}, "type": "category", "autorange": "reversed"}  # first row on top
        layout["xaxis"]["type"] = "category"
    elif chart == "bubble":
        pts, top = _bubbles(rows, x, y, series)
        traces.append({"type": "scatter", "mode": "markers", "x": [p[0] for p in pts], "y": [p[1] for p in pts], "text": [f"{series}: {_g(p[2])}" for p in pts],
                       "marker": {"size": [p[2] for p in pts], "sizemode": "area", "sizeref": 2 * top / 40 ** 2, "sizemin": 3}})
    else:
        for name, pts in groups.items():
            tr = {"type": kind, "name": name or y, "x": [p[0] for p in pts], "y": [p[1] for p in pts]}
            if chart in ("line", "multi-line"):
                tr["mode"] = "lines+markers" if len(pts) <= 40 else "lines"
            if chart == "step":
                tr["mode"] = "lines"; tr["line"] = {"shape": "hv"}
            if chart in ("area", "stacked-area"):
                tr["mode"] = "lines"; tr["fill"] = "tonexty" if series else "tozeroy"
                if any(p[1] is None for p in pts):
                    _note("Plotly fills an area across a missing value: use line, or --target vega-lite")
                if chart == "stacked-area":
                    tr["stackgroup"] = "one"
            if chart == "scatter":
                tr["mode"] = "markers"
            traces.append(tr)  # a box trace with x draws one box per category
        if chart == "scatter" and len(groups) > 1:  # one entry in the legend, and a click there still takes the whole series
            tint = dict(zip(groups, _PLOTLY_COLOURS * (len(groups) // len(_PLOTLY_COLOURS) + 1)))
            traces = [{"type": kind, "name": name or "(blank)", "x": [p[0] for p in part], "y": [p[1] for p in part], "mode": "markers", "legendgroup": name or "(blank)", "showlegend": first,
                       "marker": {"color": tint[name]}} for name, first, part in _in_turns(groups)]
            if text:
                layout["xaxis"].update(categoryorder="array", categoryarray=list(dict.fromkeys(r[x] for r in rows)))  # Plotly takes them as the traces come
        if kind == "box" and series:
            layout["boxmode"] = "group"
        if chart == "stacked-bar":
            layout["barmode"] = "stack"
        if chart == "grouped-bar":
            layout["barmode"] = "group"
    return json.dumps({"data": traces, "layout": layout}, indent=1, ensure_ascii=False) + "\n"


def build_chartjs(chart, rows, x, y, series, title):
    kind = {"line": "line", "multi-line": "line", "area": "line", "step": "line", "bar": "bar", "column": "bar", "grouped-bar": "bar",
            "stacked-bar": "bar", "pie": "pie", "donut": "doughnut", "scatter": "scatter", "bubble": "bubble", "radar": "radar",
            "polar-area": "polarArea"}.get(chart)
    if not kind:
        raise ValueError(f"chartjs has no recipe for '{chart}'")
    groups = _series_split(rows, x, y, series)
    labels = list(dict.fromkeys(r[x] for r in rows))
    datasets = []
    if kind == "bubble":
        pts, top = _bubbles(rows, x, y, series)
        groups, series = {}, None
        datasets.append({"label": y, "data": [{"x": px, "y": py, "r": round(20 * math.sqrt(size / top), 1)} for px, py, size in pts]})
    for name, pts in groups.items():
        d = dict(pts)
        if kind == "scatter":
            datasets.append({"label": name or y, "data": [{"x": _num(p[0]), "y": p[1]} for p in pts]})
        else:
            ds = {"label": name or y, "data": [d.get(l) for l in labels]}
            if chart == "area":
                ds["fill"] = True
            if chart == "step":
                ds["stepped"] = True
            datasets.append(ds)
    if _FOCUS and series:
        for i, ds in enumerate(datasets):
            on = ds["label"] in _FOCUS
            ds.update(backgroundColor=_focus_colour(ds["label"]), borderColor="#ffffff" if chart == "stacked-bar" else _focus_colour(ds["label"]),
                      **({"borderWidth": 3 if on else 1.25} if kind == "line" else {"borderWidth": 1} if chart == "stacked-bar" else {}), **({"order": 0 if on else 1} if kind in ("line", "scatter") else {}))
        if chart == "stacked-bar":
            datasets.sort(key=lambda ds: ds["label"] not in _FOCUS)
    elif _FOCUS:
        datasets[0]["backgroundColor"] = [_focus_colour(l) for l in labels]
    cfg = {"type": kind, "data": {"labels": labels, "datasets": datasets},
           "options": {"responsive": True, "plugins": {"title": {"display": True, "text": title or f"{y} by {x}"},
                                                       "legend": {"display": bool(series) or kind in ("pie", "doughnut", "polarArea")}}}}
    if chart == "stacked-bar":
        cfg["options"]["scales"] = {"x": {"stacked": True}, "y": {"stacked": True}}
    if chart == "area":
        cfg["options"]["scales"] = {"y": {"beginAtZero": True}}  # only bars start at 0 by themselves
    return json.dumps(cfg, indent=1, ensure_ascii=False) + "\n"


def build_matplotlib(chart, rows, x, y, series, title, out):
    groups = _series_split(rows, x, y, series)
    out = out or "chart.png"
    lines = ["import matplotlib", "matplotlib.use('Agg')", "import matplotlib.pyplot as plt", "",
             "fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)"]
    t = title or f"{y} by {x}"
    if chart in ("waterfall", "dumbbell", "bullet"):
        if chart == "waterfall":
            xs = [r[x] for r in rows]; ys = [_num(r[y]) for r in rows]
            lines += [f"xs, ys = {xs!r}, {ys!r}", "start, bottoms, colors = 0, [], []",
                      "for v in ys:", "    bottoms.append(start if v >= 0 else start + v); colors.append('#2a78d6' if v >= 0 else '#e34948'); start += v",
                      "ax.bar(xs, [abs(v) for v in ys], bottom=bottoms, color=colors)", "ax.axhline(0, color='#333', linewidth=0.8)",
                      "for i in range(len(xs) - 1):", "    ax.plot([i + 0.4, i + 0.6], [bottoms[i] + abs(ys[i]) if ys[i] >= 0 else bottoms[i]] * 2, color='#999', linewidth=1)",
                      f"ax.set_xlabel({x!r}); ax.set_ylabel({y!r})"]
        elif chart == "dumbbell":
            cats, a, b, names = _two_ends(rows, x, y, series)
            lines += [f"cats, a, b = {cats!r}, {a!r}, {b!r}", "ax.hlines(cats, a, b, color='#bbb', linewidth=3)",
                      f"ax.scatter(a, cats, s=80, color='#2a78d6', label={names[0]!r}, zorder=3)", f"ax.scatter(b, cats, s=80, color='#e34948', label={names[1]!r}, zorder=3)",
                      "ax.invert_yaxis()", f"ax.set_xlabel({y!r})", "ax.legend()"]
        else:
            if not _Y2:
                raise ValueError("bullet needs --y2 <target column>")
            cats = [r[x] for r in rows]; act = [_num(r[y]) for r in rows]; tgt = [_num(r[_Y2]) for r in rows]
            if series:
                lines.append(f"ax.barh({cats!r}, {[_num(r[series]) for r in rows]!r}, height=0.8, color='#d9d9d9', label={series!r})")
            lines += [f"ax.barh({cats!r}, {act!r}, height=0.35, color='#2a78d6', label={y!r})",
                      f"ax.scatter({tgt!r}, {cats!r}, marker='|', s=400, color='#222', linewidths=3, label={_Y2!r}, zorder=3)",
                      "ax.invert_yaxis()", f"ax.set_xlabel({y!r})", "ax.legend(loc='lower right')"]
        lines += ["ax.spines[['top','right']].set_visible(False)", "ax.grid(axis='x' if " + repr(chart != "waterfall") + " else 'y', alpha=0.3)",
                  f"ax.set_title({t!r})", "fig.tight_layout()", f"fig.savefig({out!r}); print('wrote', {out!r})"]
        return "\n".join(lines) + "\n"
    if any(v is None for pts in groups.values() for _, v in pts):
        lines.insert(3, "nan = float('nan')  # a missing value")
    if chart == "boxplot":  # one box per category, or per category and series
        sets = {}
        for cat in dict.fromkeys(r[x] for r in rows):
            for name, pts in groups.items():
                sets[f"{cat}, {name}" if name else str(cat)] = [v for px, v in pts if px == cat and v is not None]
        sets = {k: v for k, v in sets.items() if v}
        lines.append(f"ax.boxplot({list(sets.values())!r}, tick_labels={list(sets)!r})")
        groups, series = {}, None
    cats, wide = list(dict.fromkeys(r[x] for r in rows)), 0.8 / max(len(groups), 1)
    if chart in ("bar", "column", "grouped-bar") and len(groups) > 1:
        lines.append(f"ax.set_xticks(range({len(cats)}), {cats!r})")
    mixed = []
    for i, (name, pts) in enumerate(groups.items()):
        if chart in ("pie", "donut", "histogram", "scatter"):  # no mark for a missing value
            pts = [p for p in pts if p[1] is not None and (chart != "scatter" or _num(p[0]) is not None)]
        xs = [p[0] for p in pts]
        ys = [math.nan if p[1] is None else p[1] for p in pts]
        label, wide_line, tint = f", label={name!r}" if name else "", 2, ""
        dot = "o" if not _FOCUS or name in _FOCUS else "."
        if _FOCUS and series:
            on, tint = name in _FOCUS, f", color={_focus_colour(name)!r}"
            label = label if on else f", label={_rest(_FOCUS_NAMES, series)!r}" if name == next(n for n in groups if n not in _FOCUS) else ""
            wide_line, tint = (3, tint + ", zorder=3") if on else (1.25, tint)
        elif _FOCUS:
            tint = f", color={[_focus_colour(v) for v in xs]!r}"
        if chart in ("line", "multi-line", "step"):
            ds = ", drawstyle='steps-post'" if chart == "step" else ""
            lines.append(f"ax.plot({xs!r}, {ys!r}, marker={dot!r}, linewidth={wide_line}{ds}{tint}{label})")
        elif chart == "area":
            lines.append(f"ax.fill_between(range(len({xs!r})), {ys!r}, alpha=0.35{label}); ax.plot({ys!r}, linewidth=2); ax.set_xticks(range(len({xs!r})), {xs!r})")
        elif chart in ("bar", "column", "grouped-bar") and len(groups) > 1:  # side by side, not on top of each other
            at = [round(cats.index(v) + (i - (len(groups) - 1) / 2) * wide, 4) for v in xs]
            lines.append(f"ax.bar({at!r}, {ys!r}, width={round(wide, 4)}{tint}{label})")
        elif chart in ("bar", "column", "grouped-bar"):
            lines.append(f"ax.bar({xs!r}, {ys!r}{tint}{label})")
        elif chart == "scatter" and len(groups) > 1 and not _FOCUS:  # one call for all points, mixed, and an empty one per series for the legend
            mixed += [(_num(v), w, f"C{i % 10}") for v, w in zip(xs, ys)]
            lines.append(f"ax.scatter([], [], color='C{i % 10}'{label})")
        elif chart == "scatter":
            lines.append(f"ax.scatter({[_num(v) for v in xs]!r}, {ys!r}{tint}{label})")
        elif chart == "histogram":
            edges, _, ticks = _bars(ys) or ("auto", None, None)
            lines.append(f"ax.hist({ys!r}, bins={edges!r})" + (f"; ax.set_xticks({ticks!r})" if ticks else ""))
        elif chart in ("pie", "donut"):
            wp = ", wedgeprops=dict(width=0.4)" if chart == "donut" else ""
            lines.append(f"ax.pie({ys!r}, labels={xs!r}, autopct='%1.0f%%', startangle=90{wp}); ax.axis('equal')")
        else:
            raise ValueError(f"matplotlib has no recipe for '{chart}'")
    if mixed:
        mx, my, mc = map(list, zip(*_mixed(mixed)))
        lines.append(f"ax.scatter({mx!r}, {my!r}, c={mc!r})")
    if chart not in ("pie", "donut"):
        lines += [f"ax.set_xlabel({x!r}); ax.set_ylabel({y!r})" if chart != "histogram" else f"ax.set_xlabel({y!r}); ax.set_ylabel('count')", "ax.spines[['top','right']].set_visible(False)", "ax.grid(axis='y', alpha=0.3)"]
        if len(rows) > 8:
            lines.append("plt.setp(ax.get_xticklabels(), rotation=45, ha='right')")
    lines += [f"ax.set_title({t!r})", "ax.legend()" if series else "", "fig.tight_layout()",
              f"fig.savefig({out!r}); print('wrote', {out!r})"]
    return "\n".join(l for l in lines if l) + "\n"


BLOCKS = "\u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588"


def _say(v) -> str:
    """A number for a reader: up to six digits, all of them from a million up, never an exponent."""
    return _g(v if abs(v) >= 1e6 else float(f"{v:g}"))


def build_terminal(chart, rows, x, y, series, title):
    """Unicode charts for chat replies and terminals: sparkline (line, sparkline), block bars (bar, column)."""
    groups = _series_split(rows, x, y, series)
    out = [title or f"{y} by {x}"]
    if chart in ("line", "sparkline", "multi-line", "area", "step"):
        for name, pts in groups.items():
            vals = [v for _, v in pts if v is not None]
            if not vals:
                out.append(f"{name or y}: no value")
                continue
            lo, hi = min(vals), max(vals)
            spark = "".join(BLOCKS[0 if hi == lo else int((v - lo) / (hi - lo) * 7)] for v in vals)
            label = f"{name}: " if name else ""
            out.append(f"{label}{spark}  {_say(vals[0])} -> {_say(vals[-1])} (min {_say(lo)}, max {_say(hi)}, {len(vals)} points, {pts[0][0]} to {pts[-1][0]})")
        return "\n".join(out) + "\n"
    if chart in ("bar", "column"):
        pts = groups[""] if "" in groups else [p for g in groups.values() for p in g]
        width = max(len(str(k)) for k, _ in pts)
        hi = max([v for _, v in pts if v is not None] + [0]) or 1
        for k, v in pts:
            out.append(f"{str(k):<{width}}  {BLOCKS[-1] * int(round((v or 0) / hi * 30)):<30} {'no value' if v is None else _say(v)}")
        return "\n".join(out) + "\n"
    raise ValueError(f"terminal has no recipe for '{chart}' (line, sparkline, bar, column, table)")


def build_echarts(chart, rows, x, y, series, title):
    """Apache ECharts option JSON. Covers the cartesian basics plus pie, radar, funnel, sankey, heatmap."""
    if chart == "heatmap":
        rows = _merged(chart, rows, x, y, series)
    groups = _series_split(rows, x, y, None if chart in ("pie", "donut", "funnel") else series)
    parts = [{"name": name, "value": v} for name, v in groups.get("", [])]
    t = title or f"{y} by {x}"
    opt = {"title": {"text": t}, "tooltip": {"trigger": "axis"}, "legend": {"show": bool(series)}, "grid": {"containLabel": True}}
    xs = list(dict.fromkeys(r[x] for r in rows))
    kind = {"line": "line", "multi-line": "line", "step": "line", "area": "line", "stacked-area": "line", "bar": "bar", "column": "bar",
            "grouped-bar": "bar", "stacked-bar": "bar", "stacked-bar-100": "bar", "scatter": "scatter", "bubble": "scatter",
            "pie": "pie", "donut": "pie", "radar": "radar", "funnel": "funnel", "sankey": "sankey", "alluvial": "sankey", "heatmap": "heatmap"}.get(chart)
    if not kind:
        raise ValueError(f"echarts has no recipe for '{chart}'")
    if kind == "pie":
        opt["tooltip"] = {"trigger": "item"}; opt["legend"] = {"show": True}
        opt["series"] = [{"type": "pie", "radius": ["45%", "70%"] if chart == "donut" else "65%", "label": {"formatter": "{b}: {d}%"},
                          "data": parts}]
    elif kind == "funnel":
        opt["tooltip"] = {"trigger": "item"}
        opt["series"] = [{"type": "funnel", "sort": "descending", "label": {"formatter": "{b}: {c}"}, "data": parts}]
    elif kind == "sankey":
        nodes = list(dict.fromkeys([r[x] for r in rows] + [r[series] for r in rows]))
        opt["tooltip"] = {"trigger": "item"}
        opt["series"] = [{"type": "sankey", "data": [{"name": n} for n in nodes], "links": [{"source": r[x], "target": r[series], "value": _num(r[y])} for r in rows]}]
    elif kind == "radar":
        axes = list(dict.fromkeys(r[x] for r in rows))
        opt["radar"] = {"indicator": [{"name": a} for a in axes]}
        opt["tooltip"] = {"trigger": "item"}; opt["legend"] = {"show": True}
        opt["series"] = [{"type": "radar", "data": [{"name": name or y, "value": [dict(pts).get(a) for a in axes]} for name, pts in groups.items()]}]
    elif kind == "heatmap":
        ys = list(dict.fromkeys(r[series] for r in rows))
        vals = [v for v in (_num(r[y]) for r in rows) if v is not None] or [0]
        opt["tooltip"] = {"trigger": "item"}
        opt["xAxis"] = {"type": "category", "data": xs}; opt["yAxis"] = {"type": "category", "data": ys, "inverse": True}  # first row on top
        opt["visualMap"] = {"min": min(vals), "max": max(vals), "calculable": True, "orient": "horizontal", "left": "center", "bottom": 0}
        opt["series"] = [{"type": "heatmap", "data": [[xs.index(r[x]), ys.index(r[series]), _num(r[y])] for r in rows], "label": {"show": True}}]
    elif kind == "scatter":
        opt["tooltip"] = {"trigger": "item"}
        opt["xAxis"] = {"type": "value", "name": x, "scale": True}; opt["yAxis"] = {"type": "value", "name": y, "scale": True}  # else both start at 0, and years are one stripe
        if chart == "bubble":
            pts, top = _bubbles(rows, x, y, series)
            opt["legend"] = {"show": False}
            opt["series"] = [{"type": "scatter", "name": y, "data": [{"value": list(p), "symbolSize": round(40 * math.sqrt(p[2] / top), 1)} for p in pts],
                              "itemStyle": {"opacity": 0.6}}]
        else:
            opt["series"] = [{"type": "scatter", "name": name or ("(blank)" if series else y), "data": [[_num(px), py] for px, py in part], "symbolSize": 12}
                             for name, _, part in (_in_turns(groups) if len(groups) > 1 else [("", True, pts) for pts in groups.values()])]  # parts of one name share a colour and a legend entry
    else:
        opt["xAxis"] = {"type": "category", "data": xs, "name": x, "boundaryGap": kind == "bar"}
        opt["yAxis"] = {"type": "value", "name": y}
        ser = []
        for name, pts in groups.items():
            d = dict(pts)
            item = {"type": kind, "name": name or y, "data": [d.get(v) for v in xs]}
            if chart == "step":
                item["step"] = "end"
            if chart in ("area", "stacked-area"):
                item["areaStyle"] = {}
            if chart in ("stacked-area", "stacked-bar", "stacked-bar-100"):
                item["stack"] = "total"
            if chart in ("line", "multi-line", "area", "stacked-area"):
                item["smooth"] = False; item["symbol"] = "circle" if len(pts) <= 40 else "none"
            ser.append(item)
        opt["series"] = ser
        if chart == "stacked-bar-100":
            opt["yAxis"]["max"] = 100
            totals = {v: sum((dict(pts).get(v) or 0) for pts in groups.values()) for v in xs}
            for item in ser:
                item["data"] = [round(100 * (val or 0) / totals[v], 2) if totals[v] else 0 for v, val in zip(xs, item["data"])]
    return json.dumps(opt, indent=1, ensure_ascii=False) + "\n"


def build_pptx(chart, rows, x, y, series, title, out):
    """A python-pptx script that writes a native, editable PowerPoint chart. Run it with cw.py render --target pptx."""
    kind = {"bar": "BAR_CLUSTERED", "column": "COLUMN_CLUSTERED", "grouped-bar": "COLUMN_CLUSTERED", "stacked-bar": "COLUMN_STACKED",
            "stacked-bar-100": "COLUMN_STACKED_100", "line": "LINE_MARKERS", "multi-line": "LINE_MARKERS", "area": "AREA", "stacked-area": "AREA_STACKED",
            "pie": "PIE", "donut": "DOUGHNUT", "radar": "RADAR", "scatter": "XY_SCATTER", "bubble": "BUBBLE"}.get(chart)
    if not kind:
        raise ValueError(f"pptx has no native chart for '{chart}'; insert a PNG from the vega-lite target instead")
    groups = _series_split(rows, x, y, series)
    out = out or "chart.pptx"
    t = title or f"{y} by {x}"
    lines = ["from pptx import Presentation", "from pptx.chart.data import CategoryChartData, XyChartData, BubbleChartData",
             "from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION", "from pptx.util import Inches, Pt", "",
             "prs = Presentation()", "slide = prs.slides.add_slide(prs.slide_layouts[5])", f"slide.shapes.title.text = {t!r}"]
    if kind in ("XY_SCATTER", "BUBBLE"):
        lines.append("data = XyChartData()" if kind == "XY_SCATTER" else "data = BubbleChartData()")
        dots = {n or y: [(_num(px), py) for px, py in pts] for n, pts in groups.items()}
        if kind == "BUBBLE":
            dots, series = {y: _bubbles(rows, x, y, series)[0]}, None
        for name, pts in dots.items():
            lines.append(f"s = data.add_series({name!r})")
            lines += [f"s.add_data_point({', '.join(map(repr, p))})" for p in pts if None not in p]
    else:
        xs = list(dict.fromkeys(r[x] for r in rows))
        lines += ["data = CategoryChartData()", f"data.categories = {xs!r}"]
        for name, pts in groups.items():
            d = dict(pts)
            lines.append(f"data.add_series({(name or y)!r}, {[d.get(v) for v in xs]!r})")
    lines += [f"gf = slide.shapes.add_chart(XL_CHART_TYPE.{kind}, Inches(0.7), Inches(1.5), Inches(8.6), Inches(5), data)", "chart = gf.chart",
              f"chart.has_legend = {bool(series) or kind in ('PIE', 'DOUGHNUT')}", "if chart.has_legend:", "    chart.legend.position = XL_LEGEND_POSITION.BOTTOM; chart.legend.include_in_layout = False",
              "plot = chart.plots[0]",
              *(["plot.has_data_labels = True", "plot.data_labels.number_format = '0%'; plot.data_labels.show_percentage = True; plot.data_labels.show_value = False"]
                if kind in ("PIE", "DOUGHNUT") else []),
              *(["for s in plot.series:", "    s.invert_if_negative = False  # else PowerPoint fills bars below 0 with white"] if kind.startswith(("BAR", "COLUMN")) else []),
              *(["chart.value_axis.minimum_scale = 0  # PowerPoint starts later when the values are close"] if _zero_based(chart, groups) else []),
              f"prs.save({out!r}); print('wrote', {out!r})"]
    return "\n".join(lines) + "\n"


def build_xlsx(chart, rows, x, y, series, title, out):
    """An openpyxl script that writes the data to a sheet and a native Excel chart beside it."""
    kind = {"bar": ("BarChart", "bar"), "column": ("BarChart", "col"), "grouped-bar": ("BarChart", "col"), "stacked-bar": ("BarChart", "stacked"),
            "stacked-bar-100": ("BarChart", "percentStacked"), "line": ("LineChart", None), "multi-line": ("LineChart", None), "area": ("AreaChart", None),
            "stacked-area": ("AreaChart", "stacked"), "pie": ("PieChart", None), "donut": ("DoughnutChart", None), "radar": ("RadarChart", None),
            "scatter": ("ScatterChart", None), "bubble": ("BubbleChart", None)}.get(chart)
    if not kind:
        raise ValueError(f"xlsx has no native chart for '{chart}'; insert a PNG with openpyxl.drawing.image.Image instead")
    cls, style = kind
    groups = _series_split(rows, x, y, series)
    out = out or "chart.xlsx"
    t = title or f"{y} by {x}"
    xs = list(dict.fromkeys(r[x] for r in rows))
    names = [n or y for n in groups]
    table = [[v] + [dict(pts).get(v) for pts in groups.values()] for v in xs]
    if cls == "ScatterChart":  # one row per point, x as a number: Excel numbers text on the x axis 1, 2, 3
        table = [[_num(px)] + [py if i == j else None for j in range(len(names))] for i, pts in enumerate(groups.values()) for px, py in pts]
    elif cls == "BubbleChart":
        names, table = [y, series], [list(p) for p in _bubbles(rows, x, y, series)[0]]
    lines = [f"from openpyxl import Workbook", f"from openpyxl.chart import {cls}, Reference, Series", "",
             "wb = Workbook(); ws = wb.active; ws.title = 'data'", f"ws.append({[x] + names!r})"]
    lines += [f"ws.append({row!r})" for row in table]
    n = len(table); m = len(names)
    lines += [f"chart = {cls}()", f"chart.title = {t!r}", "chart.height = 9; chart.width = 18"]
    if cls in ("ScatterChart", "BubbleChart"):
        lines += [f"xref = Reference(ws, min_col=1, min_row=2, max_row={n + 1})"]
        for i, name in enumerate(names if cls == "ScatterChart" else names[:1]):
            size = f"Reference(ws, min_col=3, min_row=2, max_row={n + 1}), " if cls == "BubbleChart" else ""
            lines.append(f"chart.series.append(Series(Reference(ws, min_col={i + 2}, min_row=1, max_row={n + 1}), xref, {size}title_from_data=True))")
            if cls == "ScatterChart":  # points, not a line through them
                colour = SERIES_COLOURS[i % len(SERIES_COLOURS)].lstrip("#")
                lines += [f"s = chart.series[-1]; s.graphicalProperties.line.noFill = True; s.marker.symbol = 'circle'; s.marker.graphicalProperties.solidFill = {colour!r}",
                          f"s.marker.graphicalProperties.line.solidFill = {colour!r}"]
        lines += [f"chart.x_axis.title = {x!r}; chart.y_axis.title = {y!r}"]
    else:
        lines += [f"data = Reference(ws, min_col=2, max_col={m + 1}, min_row=1, max_row={n + 1})",
                  f"cats = Reference(ws, min_col=1, min_row=2, max_row={n + 1})",
                  "chart.add_data(data, titles_from_data=True); chart.set_categories(cats)"]
        if cls == "BarChart":
            lines.append("chart.type = 'bar'" if style == "bar" else "chart.type = 'col'")
            if style in ("stacked", "percentStacked"):
                lines.append(f"chart.grouping = {style!r}; chart.overlap = 100")
        if cls == "BarChart":
            lines += ["for s in chart.series:", "    s.invertIfNegative = False  # else Excel fills bars below 0 with white"]
        if cls == "LineChart":
            lines += ["for s in chart.series:", "    s.smooth = False; s.marker.symbol = 'circle'  # straight from point to point"]
        if cls == "AreaChart" and style == "stacked":
            lines.append("chart.grouping = 'stacked'")
        if cls not in ("PieChart", "DoughnutChart", "RadarChart"):
            lines.append(f"chart.x_axis.title = {x!r}; chart.y_axis.title = {y!r}")
        if _zero_based(chart, groups):
            lines.append("chart.y_axis.scaling.min = 0  # Excel starts later when the values are close")
    if cls not in ("PieChart", "DoughnutChart"):
        lines.append("chart.x_axis.delete = chart.y_axis.delete = False  # openpyxl 3.1.4 and later: without this Excel can hide both axes")
    lines += ["chart.title.overlay = False; chart.roundedCorners = False",
              f"chart.legend = chart.legend if {m > 1 or cls in ('PieChart', 'DoughnutChart')} else None",
              f"ws.add_chart(chart, '{chr(ord('A') + m + 2)}2')", f"wb.save({out!r}); print('wrote', {out!r})"]
    return "\n".join(lines) + "\n"


def build_quickchart(chart, rows, x, y, series, title):
    """A QuickChart image URL (Chart.js 4 config) and the markdown image line; no install, renders remotely."""
    import urllib.parse
    cfg = json.loads(build_chartjs(chart, rows, x, y, series, title))
    url = "https://quickchart.io/chart?version=4&w=800&h=400&c=" + urllib.parse.quote(json.dumps(cfg, separators=(",", ":")), safe="")
    return f"![{title or f'{y} by {x}'}]({url})\n"


def _nice_max(vals):
    """A round axis ceiling at or above the largest value (10, 50, 120, 1100...)."""
    hi = max(vals) if vals else 1
    if hi <= 0:
        return 1
    import math
    mag = 10 ** math.floor(math.log10(hi))
    for f in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if f * mag >= hi:
            return int(f * mag) if f * mag >= 10 else f * mag
    return hi


def _axis_ends(vals) -> str:
    """Round axis ends that hold 0 and every value; below 0 the axis starts under the smallest one."""
    low = [-v for v in vals if v < 0]
    return f"{'-' + _g(_nice_max(low)) if low else 0} --> {_g(_nice_max(vals))}"


def build_plantuml(chart, rows, x, y, series, title):
    """PlantUML @startchart (1.2026.0+): bar, line, area, scatter series on shared axes; no pie."""
    kind = {"bar": "bar", "column": "bar", "grouped-bar": "bar", "stacked-bar": "bar", "line": "line", "multi-line": "line",
            "sparkline": "line", "area": "area", "stacked-area": "area", "scatter": "scatter"}.get(chart)
    if not kind:
        raise ValueError(f"plantuml has no chart recipe for '{chart}' (bar, column, grouped-bar, stacked-bar, line, multi-line, area, stacked-area, scatter)")
    groups = _series_split(rows, x, y, series)
    if kind == "scatter":
        groups = {name: [p for p in pts if p[1] is not None] for name, pts in groups.items()}
    gaps = sum(v is None for pts in groups.values() for _, v in pts)
    if gaps:
        _note(f"{gaps} missing value{'s' * (gaps > 1)} written as 0: drop or fill the rows, or use --target vega-lite")
    t = title or f"{y} by {x}"
    lines = ["@startchart", f"title {_mq(t)}"]
    if chart in ("stacked-bar", "stacked-area"):
        lines.append("stackMode stacked")
    vals = [v for pts in groups.values() for _, v in pts if v is not None]
    colour = {name: f" {SERIES_COLOURS[i % len(SERIES_COLOURS)]}" if len(groups) > 1 else "" for i, name in enumerate(groups)}
    if kind == "scatter":
        xs = [_num(px) for pts in groups.values() for px, _ in pts]
        if any(v is None for v in xs):
            raise ValueError("plantuml scatter needs a numeric x column")
        lines += [f"h-axis {_mq(x)} {_axis_ends(xs)}", f"v-axis {_mq(y)} {_axis_ends(vals)}"]
        for name, pts in groups.items():
            lines.append(f"scatter {_mq(name or y)} [" + ", ".join(f"({_g(_num(px))}, {_g(py)})" for px, py in pts) + "]" + colour[name])
    else:
        xs = list(dict.fromkeys(r[x] for r in rows))
        if chart in ("stacked-bar", "stacked-area"):
            vals = [sum(dict(p).get(v) or 0 for p in groups.values()) for v in xs]
        if any("," in str(v) for v in xs):
            _note("PlantUML splits an axis label at a comma, quoted or not: commas in labels written as semicolons")
        lines += ["h-axis [" + ", ".join(str(v).replace(",", ";") for v in xs) + "]", f"v-axis {_mq(y)} {_axis_ends(vals)}"]
        for name, pts in groups.items():
            d = dict(pts)
            lines.append(f"{kind} {_mq(name or y)} [" + ", ".join(_g(d.get(v)) for v in xs) + "]" + colour[name])
    if len(groups) > 1:
        lines.append("legend right")
    lines.append("@endchart")
    return "\n".join(lines) + "\n"


def build_d2(chart, rows, x, y, series, title):
    """D2 has no data charts; it draws node-and-edge diagrams, so only network and tree shapes are built here.
    network: --x source, --series target, --y weight (edge label). tree/dendrogram: --x child, --series parent."""
    if chart not in ("network", "tree", "dendrogram"):
        raise ValueError(f"d2 draws diagrams, not data charts: no recipe for '{chart}' (network, tree, dendrogram)")
    if not series:
        raise ValueError(f"{chart} needs --series (target or parent column)")
    t = title or f"{x} to {series}"
    lines = [f"# {t}", "direction: " + ("down" if chart != "network" else "right")]
    for r in rows:
        a, b = str(r[x]).strip(), str(r[series]).strip()
        if not a or not b:
            continue
        w = _num(r[y]) if y else None
        if chart == "network":
            lines.append(f"{_d2id(a)} -> {_d2id(b)}" + (f": {_g(w)}" if w is not None else ""))
        else:
            lines.append(f"{_d2id(b)} -> {_d2id(a)}" + (f": {_g(w)}" if w is not None and chart == "dendrogram" else ""))
    return "\n".join(lines) + "\n"


def _d2id(s):
    return s if re.fullmatch(r"[A-Za-z0-9_]+", s) else '"' + s.replace('"', "'") + '"'


def _iso_utc(v) -> str:
    """A date as Observable Plot should read it. Its time scale is UTC, and a time of day or 1/31/2026 would parse as local time."""
    v = str(v).strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", v)
    if m:
        return f"{m[3] if len(m[3]) == 4 else '20' + m[3][-2:]}-{m[1]:0>2}-{m[2]:0>2}"
    return v.replace(" ", "T") + "Z" if ":" in v else v


def build_observable_plot(chart, rows, x, y, series, title):
    """Observable Plot 0.6 marks as a JS snippet (data inline); --html wraps it in a page with the UMD build."""
    groups = _series_split(rows, x, y, series)
    data = [{"x": px, "y": py, **({"s": name} if series else {})} for name, pts in groups.items() for px, py in pts]
    for d in data:
        if _num(d["x"]) is not None and not _is_time(d["x"]):
            d["x"] = _num(d["x"])
    if series and all(_num(d["s"]) is not None for d in data):
        for d in data:
            d["s"] = _num(d["s"])  # a numeric series column (bubble size) stays a number
    if chart == "connected-scatter" and series:
        data.sort(key=lambda d: d["s"])  # the path runs in the order of the labels
    xt = all(_is_date(d["x"]) for d in data)
    order = {k: list(dict.fromkeys(d[k] for d in data)) if f and _has_order(rows, f) else [] for k, f in (("x", x), ("s", series))}
    if chart in ("line", "multi-line", "sparkline", "step", "area", "stacked-area", "slope", "range-band") and isinstance(data[0]["x"], str) and not xt:
        order["x"] = list(dict.fromkeys(d["x"] for d in data))  # a line runs in the order of the file
    if xt:
        order["x"] = []  # a time scale needs no list
        for d in data:
            d["x"] = f"__DATE__{_iso_utc(d['x'])}"
    if chart == "scatter" and series:
        data = _mixed(data)
    s = (', stroke: "s"' if series else "") + (", marker: true" if chart in ("line", "multi-line") and len(data) <= 40 * len(groups) else "")  # a point between two gaps has no line
    f = ', fill: "s"' if series else ""
    swarm = ', fy: "x"' if isinstance(data[0]["x"], str) and len({d["x"] for d in data}) > 1 else ""  # one row per group
    ys = [d["y"] for d in data if d["y"] is not None] or [0]
    edges, width, ticks = (_bars(ys) if chart == "histogram" else None) or (None, None, None)
    if edges and max(ys) == edges[-1]:
        edges[-1] += width * 1e-6  # Plot leaves out a value that stands on the last edge
    cuts = f", thresholds: {json.dumps(edges)}" if edges else ""
    middle = (min(ys) + max(ys)) / 2  # labels turn white on the darker half of the cells
    t = title or f"{y} by {x}"
    opts = {"line": f'Plot.lineY(data, {{x: "x", y: "y"{s}}})', "multi-line": f'Plot.lineY(data, {{x: "x", y: "y"{s}}})',
            "sparkline": f'Plot.lineY(data, {{x: "x", y: "y"{s}}})', "step": f'Plot.lineY(data, {{x: "x", y: "y", curve: "step-after"{s}}})',
            "connected-scatter": 'Plot.line(data, {x: "x", y: "y", marker: true})' + (', Plot.text(data, {x: "x", y: "y", text: d => String(d.s), dx: 8, dy: -6, textAnchor: "start"})' if series else ""),
            "area": f'Plot.areaY(data, {{x: "x", y: "y"{f}}})', "stacked-area": f'Plot.areaY(data, {{x: "x", y: "y"{f}}})',
            "column": f'Plot.barY(data, {{x: "x", y: "y"{f}}})', "stacked-bar": f'Plot.barY(data, {{x: "x", y: "y"{f}}})',
            "bar": f'Plot.barX(data, {{y: "x", x: "y", sort: {{y: "-x"}}{f}}})',
            "grouped-bar": 'Plot.barY(data, {x: "s", y: "y", fill: "s", fx: "x"})',
            "stacked-bar-100": 'Plot.barY(data, Plot.stackY({offset: "normalize"}, {x: "x", y: "y", fill: "s"}))',
            "diverging-bar": 'Plot.barX(data, {y: "x", x: "y", fill: d => d.y < 0 ? "#c0392b" : "#2a78d6", sort: {y: "x"}})',
            "lollipop": f'Plot.ruleX(data, {{x: "x", y: "y"}}), Plot.dot(data, {{x: "x", y: "y", fill: "currentColor"}})',
            "dot-plot": f'Plot.dot(data, {{x: "y", y: "x", fill: "currentColor", sort: {{y: "-x"}}}})',
            "scatter": f'Plot.dot(data, {{x: "x", y: "y"{s}}})', "bubble": 'Plot.dot(data, {x: "x", y: "y", r: "s"})',
            "strip": f'Plot.tickX(data, {{x: "y", y: "x"}})', "beeswarm": f'Plot.dot(data, Plot.dodgeY({{x: "y"{swarm}, fill: "currentColor"}}))',
            "boxplot": 'Plot.boxY(data, {fx: "x", x: "s", y: "y", fill: "s"})' if series else 'Plot.boxY(data, {x: "x", y: "y"})', "histogram": f'Plot.rectY(data, Plot.binX({{y: "count"}}, {{x: "y"{cuts}}}))',
            "heatmap": f'Plot.cell(data, {{x: "x", y: "s", fill: "y"}}), Plot.text(data, {{x: "x", y: "s", text: "y", fill: d => d.y > {_g(middle)} ? "white" : "black"}})',
            "correlogram": 'Plot.cell(data, {x: "x", y: "s", fill: "y"})', "adjacency-matrix": 'Plot.cell(data, {x: "x", y: "s", fill: "y"})',
            "calendar-heatmap": 'Plot.cell(data, {x: d => d3.utcWeek.count(d3.utcYear(d.x), d.x), y: d => d.x.getUTCDay(), fill: "y"})',
            "waffle": f'Plot.waffleY(data, {{x: "x", y: "y"{f}}})', "small-multiples": 'Plot.barY(data, {x: "x", y: "y", fx: "s"})',
            "density-2d": 'Plot.density(data, {x: "x", y: "y"}), Plot.dot(data, {x: "x", y: "y", r: 1})',
            "hexbin": 'Plot.dot(data, Plot.hexbin({r: "count"}, {x: "x", y: "y"}))',
            "slope": 'Plot.lineY(data, {x: "x", y: "y", stroke: "s", marker: true}), Plot.text(data, Plot.selectLast({x: "x", y: "y", z: "s", text: "s", textAnchor: "start", dx: 6}))',
            "choropleth": None}
    if _Y2:
        y2 = {r[x]: _num(r[_Y2]) for r in rows}
        for d in data:
            d["y2"] = y2.get(d["x"]) if not xt else y2.get(next((k for k in y2 if f"__DATE__{_iso_utc(k)}" == d["x"]), None))
        opts["range-band"] = 'Plot.areaY(data, {x: "x", y1: "y", y2: "y2", fillOpacity: 0.3}), Plot.lineY(data, {x: "x", y: "y"}), Plot.lineY(data, {x: "x", y: "y2"})'
        opts["timeline"] = 'Plot.barX(data, {y: "x", x1: "y", x2: "y2"})'
        opts["dumbbell"] = 'Plot.link(data, {x1: "y", x2: "y2", y: "x"}), Plot.dot(data, {x: "y", y: "x", fill: "#2a78d6"}), Plot.dot(data, {x: "y2", y: "x", fill: "#e34948"})'
    if chart == "small-multiples" and series:  # panels and unordered bars by value, not A to Z (Few 2012 p. 264-266)
        ranked = [f'{c}: "-y"' for c, k in (("fx", "s"), ("x", "x")) if not all(_ORDERED_LABEL.match(str(d[k]).replace("__DATE__", "")) for d in data)]
        if ranked:
            opts[chart] = opts[chart].replace("})", f", sort: {{{', '.join(ranked)}, reduce: \"mean\"}}}})")
    mark = opts.get(chart)
    if not mark:
        raise ValueError(f"observable-plot has no recipe for '{chart}' (cw.py show {chart} --section build; range-band, timeline and dumbbell need --y2)")
    if chart in ("grouped-bar", "stacked-bar-100", "small-multiples", "heatmap", "correlogram", "adjacency-matrix", "bubble", "slope") and not series:
        raise ValueError(_needs_series(chart))
    cells = chart in ("heatmap", "correlogram", "adjacency-matrix")

    def scale(name, label, key, *more):  # the file's order for labels that have one: Plot sorts A to Z too
        dom = ["domain: " + json.dumps(order[key], ensure_ascii=False)] if key and order[key] else []
        return f", {name}: {{" + ", ".join([*more, "label: " + json.dumps(label), *dom]) + "}"

    color = (", color: {legend: true" + (f', label: {json.dumps(y)}, scheme: "blues"' if cells or chart == "calendar-heatmap" else "") + "}") if (series and chart not in ("bubble", "connected-scatter")) or chart == "calendar-heatmap" else ""
    yzero = ', y: {grid: true, label: ' + json.dumps(y) + (', zero: true' if chart in ("column", "stacked-bar", "grouped-bar", "lollipop", "area", "stacked-area") else "") + "}"
    xlab = scale("x", x, "x")
    if chart in ("histogram", "beeswarm"):  # the value runs along x
        xlab, yzero = f", x: {{label: {json.dumps(y)}{f', ticks: {json.dumps(ticks)}' if ticks else ''}}}", ', y: {grid: true, label: "count"}' if chart == "histogram" else ", y: {axis: null}"
        if swarm:
            yzero += scale("fy", None, "x")
    elif chart == "calendar-heatmap":
        xlab, yzero = ', x: {label: "week"}', ', y: {label: null, tickFormat: Plot.formatWeekday("en", "short")}'
    if chart in ("bar", "dot-plot", "diverging-bar", "strip"):
        yzero, xlab = scale("y", None, "x" if chart == "strip" else None), ', x: {grid: true, label: ' + json.dumps(y) + ', zero: true}'
    elif cells:
        yzero = scale("y", series, "s")
    elif chart == "grouped-bar" or (chart == "boxplot" and series):
        xlab = scale("x", None, "s") + scale("fx", x, "x")
    elif chart == "small-multiples":
        xlab += scale("fx", None, "s")
    js = json.dumps(data, ensure_ascii=False)
    js = re.sub(r'"__DATE__([^"]+)"', r'new Date("\1")', js)
    marks = ("[Plot.ruleY([0]), " if chart in ("line", "multi-line", "step", "column", "stacked-bar", "grouped-bar", "lollipop", "area", "stacked-area", "histogram", "waffle", "small-multiples") else "[") + mark + "]"
    return (f"const data = {js};\n"
            f"const chart = Plot.plot({{title: {json.dumps(t)}, width: 720, height: 400, marginLeft: 60{', marginRight: 40' if chart == 'connected-scatter' else ''}{xlab}{yzero}{color}, marks: {marks}}});\n")


def build_gsheets(chart, rows, x, y, series, title):
    """Google Sheets API: the data as a values grid plus a spreadsheets.batchUpdate addChart request (sheetId 0).
    Write the values with spreadsheets.values.update on A1, then send the requests with batchUpdate."""
    basic = {"bar": ("BAR", "NOT_STACKED"), "column": ("COLUMN", "NOT_STACKED"), "grouped-bar": ("COLUMN", "NOT_STACKED"),
             "stacked-bar": ("COLUMN", "STACKED"), "stacked-bar-100": ("COLUMN", "PERCENT_STACKED"), "line": ("LINE", "NOT_STACKED"),
             "multi-line": ("LINE", "NOT_STACKED"), "area": ("AREA", "NOT_STACKED"), "stacked-area": ("AREA", "STACKED"),
             "step": ("STEPPED_AREA", "NOT_STACKED"), "scatter": ("SCATTER", "NOT_STACKED")}
    if chart not in basic and chart not in ("pie", "donut"):
        raise ValueError(f"gsheets has no builder for '{chart}' (kb/targets/gsheets.md lists the other EmbeddedChart specs to write by hand)")
    groups = _series_split(rows, x, y, series)
    xs = list(dict.fromkeys(r[x] for r in rows))
    names = [n or y for n in groups]
    table = [[v] + [dict(pts).get(v) for pts in groups.values()] for v in xs]
    if chart == "scatter":  # one row per point, x as a number
        table = [[_num(px)] + [py if i == j else None for j in range(len(names))] for i, pts in enumerate(groups.values()) for px, py in pts]
    values = [[x] + names] + table
    n, m = len(table), len(names)
    t = title or f"{y} by {x}"

    def rng(col):
        return {"sourceRange": {"sources": [{"sheetId": 0, "startRowIndex": 0, "endRowIndex": n + 1, "startColumnIndex": col, "endColumnIndex": col + 1}]}}

    if chart in ("pie", "donut"):
        spec = {"title": t, "pieChart": {"legendPosition": "LABELED_LEGEND", "domain": rng(0), "series": rng(1), **({"pieHole": 0.5} if chart == "donut" else {})}}
    else:
        ct, st = basic[chart]
        cat, val = ("LEFT_AXIS", "BOTTOM_AXIS") if ct == "BAR" else ("BOTTOM_AXIS", "LEFT_AXIS")  # the API refuses a series on the category axis
        zero = {"viewWindowOptions": {"viewWindowMin": 0, "viewWindowMode": "EXPLICIT"}} if _zero_based(chart, groups) else {}
        spec = {"title": t, "basicChart": {"chartType": ct, "stackedType": st, "legendPosition": "BOTTOM_LEGEND" if m > 1 else "NO_LEGEND", "headerCount": 1,
                                           "axis": [{"position": cat, "title": x}, {"position": val, "title": y, **zero}],
                                           "domains": [{"domain": rng(0)}], "series": [{"series": rng(i + 1), "targetAxis": val} for i in range(m)]}}
    req = {"addChart": {"chart": {"spec": spec, "position": {"overlayPosition": {"anchorCell": {"sheetId": 0, "rowIndex": 0, "columnIndex": m + 2}, "widthPixels": 720, "heightPixels": 400}}}}}
    return json.dumps({"range": "A1", "values": values, "requests": [req]}, indent=1, ensure_ascii=False) + "\n"


def build_docx(chart, rows, x, y, series, title, out, data_path):
    """A python-docx script: renders the Vega-Lite spec to PNG in memory (vl_convert) and writes a Word document
    with a heading, the picture at 6 in wide and a caption. Run it with cw.py render --target docx."""
    spec = build_vega_lite(chart, rows, x, y, series, title, data_path)
    t = title or f"{y} by {x}"
    out = out or "chart.docx"
    lines = ["import io, json", "import vl_convert as vlc", "from docx import Document", "from docx.shared import Inches", "",
             f"spec = {spec.strip()!r}", "png = vlc.vegalite_to_png(spec, scale=2)", "doc = Document()", f"doc.add_heading({t!r}, level=2)",
             "doc.add_picture(io.BytesIO(png), width=Inches(6))",
             f"cap = doc.add_paragraph({('Figure: ' + t + '. ' + chart + ' of ' + y + ' by ' + x + '.')!r}); cap.style = doc.styles['Caption']",
             f"doc.save({out!r}); print('wrote', {out!r})"]
    return "\n".join(lines) + "\n"


HTML_PLOT = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
<script src="https://cdn.jsdelivr.net/npm/@observablehq/plot@0.6"></script>
<style>body{{font-family:system-ui,sans-serif;margin:16px}}</style></head>
<body><div id="chart" role="img" aria-label="{title}"></div>
<script>{spec}
document.getElementById('chart').append(chart);</script></body></html>
"""


HTML_ECHARTS = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@6/dist/echarts.min.js"></script></head>
<body><div id="chart" style="max-width:900px;height:420px" role="img" aria-label="{title}"></div>
<script>const chart = echarts.init(document.getElementById('chart')); chart.setOption({spec}); window.addEventListener('resize', () => chart.resize());</script></body></html>
"""

HTML_VL = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/vega@6"></script>
<script src="https://cdn.jsdelivr.net/npm/vega-lite@6"></script>
<script src="https://cdn.jsdelivr.net/npm/vega-embed@7"></script>
<style>body{{font-family:system-ui,sans-serif;margin:16px}}#vis{{width:100%;max-width:900px}}</style></head>
<body><div id="vis"></div>
<script>vegaEmbed('#vis', {spec}, {{actions: false}});</script></body></html>
"""
HTML_PLOTLY = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<script src="https://cdn.plot.ly/plotly-4.3.1.min.js" charset="utf-8"></script></head>
<body><div id="chart" style="max-width:900px;height:420px"></div>
<script>const fig = {spec}; Plotly.newPlot('chart', fig.data, fig.layout, {{responsive: true, displaylogo: false}});</script></body></html>
"""
HTML_CHARTJS = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head>
<body><div style="max-width:900px"><canvas id="chart" role="img" aria-label="{title}"></canvas></div>
<script>new Chart(document.getElementById('chart'), {spec});</script></body></html>
"""
HTML_TABLE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title>
<body style="font:16px/1.4 system-ui,sans-serif;margin:2em">
{spec}
</body></html>
"""
HTML_WRAPPERS = {"vega-lite": HTML_VL, "plotly": HTML_PLOTLY, "chartjs": HTML_CHARTJS, "echarts": HTML_ECHARTS, "observable-plot": HTML_PLOT, "html": HTML_TABLE}


# ---------------------------------------------------------------- tables
# Few 2012 ch. 8: numbers to the right with one count of decimals, words to the left, order by value, light rules only.
_NO_VALUE = {"", "-", "–", "—", "n/a", "na", "nan", "none", "null", "?", "tbd", "...", "…"}
_NUM_CELL = re.compile(r"[~≈<>≤≥±]*\s*(?P<sign>[-−–+]?)\s*(?P<cur>US\$|[$€£¥])?\s*(?P<int>\d{1,3}(?:,\d{3})+|\d+)?(?P<dec>\.\d+)?"
                       r"(?:[eE](?P<exp>[-+]?\d{1,3}))?\s*(?P<unit>%|[×°][CF]?|[^\W\d_]{0,12}(?:/[^\W\d_]{1,8})?)")
# Numbers that name a thing: codes always, positions only when nobody asked for them as a value.
_CODES = {"id", "year", "zip", "code", "key", "phone", "isbn", "pid", "arxiv", "fips", "geoid", "apn", "tract"}
_POSITIONS = {"no", "nr", "issue", "pr", "line", "lines", "step", "rank", "port", "version", "page", "pages", "chapter", "ch", "phase", "week", "day",
              "date", "seed", "level", "run", "round", "tier", "index", "priority", "order", "row", "col", "case", "session", "frame", "shot", "part",
              "scene", "take", "batch", "status", "exit", "pin", "gpio", "idx", "bit", "flag", "option", "channel", "slot", "register", "address",
              "item", "question", "section"}
_UNIT_FAMILIES = [set(f.split()) for f in ("k K M B bn T thousand million billion", "B KB kB MB GB TB KiB MiB GiB TiB",
                                           "ns us µs ms s sec min m h hr d", "mm cm m km in ft mi", "mg g kg t")]


def _no_value(v) -> bool:
    return str(v or "").strip().lower() in _NO_VALUE


def _cell(v):
    """A table cell as {v, dec, unit, cur}, or None when it is not one number. Markdown emphasis and links are looked through;
    a number in backticks is code (a default, a flag), not a measurement."""
    t = str(v or "")
    if len(t) > 400:
        return None
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = html.unescape(re.sub(r"\[\^[^\]]*\]|</?[a-zA-Z][^>]*>|\*\*", "", t)).strip().rstrip("*†‡")
    neg = re.fullmatch(r"\((.*)\)", t)
    m = _NUM_CELL.fullmatch(neg[1] if neg else t)
    if not m or not (m["int"] or m["dec"]) or re.match(r"0\d", m["int"] or ""):
        return None
    exp = int(m["exp"] or 0)
    x = float((m["int"] or "0").replace(",", "") + (m["dec"] or "") + f"e{exp}")
    if x == math.inf:
        return None
    return {"v": -x if neg or m["sign"] in ("-", "−", "–") else x, "dec": max(0, len(m["dec"] or ".") - 1 - exp), "unit": m["unit"], "cur": m["cur"] or ""}


def _is_label(name, nums, words=_CODES) -> bool:
    years = all(1800 <= c["v"] <= 2100 and not (c["dec"] or c["unit"] or c["cur"]) for c in nums)
    said = _name_tokens(name)
    return years or str(name).strip() == "#" or bool((said & words or any(t.endswith("code") for t in said)) and not said & {"count", "total", "sum"})


def _date_key(v, day_first):
    """A label that sorts by time: 9/1/2023 becomes 2023-09-01, anything else stays as it is."""
    p = re.fullmatch(r"(\d+)/(\d+)/(\d+)", str(v).strip())
    if not p:
        return str(v)
    a, b, y = map(int, p.groups())
    return f"{y if y > 99 else y + (2000 if y < 70 else 1900):04d}-{b if day_first else a:02d}-{a if day_first else b:02d}"


def _in_order(labels, ascending=False) -> bool:
    """True when labels carry an order of their own (dates, Q1, 18-24, low/high); sorts dates and numbers left to right."""
    if a_flag("keepOrder"):
        return True
    if ascending and all(_is_time(v) or _num(v) is not None for v in labels):
        day_first = any(re.match(r"\s*(1[3-9]|[23]\d)/", str(v)) for v in labels)  # 31/12/2023; else the month leads
        labels.sort(key=lambda v: (0, _num(v), "") if _num(v) is not None else (1, 0, _date_key(v, day_first)))
    return all(_ORDERED_LABEL.match(str(v)) or _is_time(v) for v in labels)


def _table_grid(rows, x, ys, series, decimals):
    """The table as text: header, rows, total row or None, and which columns hold numbers. One row per x; the columns are
    the --y fields, or one measure spread over the values of --series."""
    if series and len(ys) > 1:
        raise ValueError("a table with --series spreads one measure: give one --y")
    keys = list(dict.fromkeys(r.get(x) or "" for r in rows))
    heads = list(dict.fromkeys(r.get(series) or "" for r in rows)) if series else list(ys)
    raw = {}
    for r in rows:
        for y in ys:
            if not _no_value(r.get(y)):
                raw.setdefault((r.get(x) or "", (r.get(series) or "") if series else y), []).append(r[y])
    shared = any(len(v) > 1 for v in raw.values())
    if shared and _AGG == "none":
        raise ValueError("several rows share one cell of the table: combine them (--agg sum or mean) or spread them with --series")
    averaged = shared and _AGG == "mean"
    value, form, rates = {}, {}, set()
    for group in [heads] if series else [[h] for h in heads]:  # one measure, one format
        name = ys[0] if series else group[0]
        texts = [v for h in group for k in keys for v in raw.get((k, h), [])]
        nums = [_cell(v) for v in texts]
        if not nums or None in nums or len({(c["unit"], c["cur"]) for c in nums}) > 1 or _is_label(name, nums):
            if series:
                raise ValueError(f"'{name}' is not one kind of number in every row: a table with --series needs a numeric --y")
            kinds = [c and (c["unit"], c["cur"]) for c in nums]
            usual = max(dict.fromkeys(kinds), key=kinds.count) if kinds else None
            odd = next((v for v, k in zip(texts, kinds) if k != usual), None)
            if usual and odd is not None:
                print(f"note: '{name}' is printed as text, because '{odd}' is not the same kind of number as the rest", file=sys.stderr)
            continue  # a column of words
        if nums[0]["unit"] == "%" or _name_tokens(name) & _RATE:
            rates |= set(group)
            if _AGG == "sum" and any(len(raw.get((k, h), [])) > 1 for k in keys for h in group):
                raise ValueError(f"several rows share one cell and '{name}' is a rate, which does not add up: --weight <column it is a rate of>, --agg mean, or spread the rows with --series")
        most = max(c["dec"] for c in nums) + averaged  # a mean carries one decimal more than its data
        low = min((abs(c["v"]) for c in nums if c["v"]), default=1)
        d = most if most <= 3 else min(most, max(3, 2 - math.floor(math.log10(low))))  # long tails: the smallest keeps 3 digits
        d = d if decimals is None else decimals
        if d < most:
            print(f"note: '{name}' rounded from {most} to {d} decimals (--decimals {most} keeps them)", file=sys.stderr)
        for h in group:
            form[h] = (d, nums[0]["unit"], nums[0]["cur"])
            for k in keys:
                n = [_cell(v)["v"] for v in raw.get((k, h), [])]
                value[k, h] = sum(n) / (len(n) if _AGG == "mean" else 1) if n else None

    if shared:
        print(f"note: several rows per cell, combined by {_AGG}", file=sys.stderr)

    def total(ks, hs, mean=False):
        n = [value[k, h] for k in ks for h in hs if value.get((k, h)) is not None]
        return sum(n) / (len(n) if mean else 1) if n else None

    def size(ks, hs):  # what ranks a row or column: a rate with a gap is not smaller for it
        return total(ks, hs, averaged or hs[0] in rates)

    def show(v, h):
        if v is None:
            return "–"
        d, unit, cur = form[h]
        q = Decimal(repr(v)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP, Context(prec=400))  # 0.5 goes up, as in a spreadsheet
        return ("-" if q < 0 else "") + cur + f"{q.copy_abs():,f}" + ("%" if unit == "%" else "")

    if series and not _in_order(heads, ascending=True):
        heads.sort(key=lambda h: -(size(keys, [h]) or 0))
    rank = heads if series else [h for h in heads if h in form][:1]
    if not _in_order(keys, ascending=bool(series)) and rank:
        keys.sort(key=lambda k: (size([k], rank) is None, -(size([k], rank) or 0)))
    unit = {h: f[1] for h, f in form.items() if f[1] not in ("", "%") and f[1].lower() not in re.split(r"[^a-z/°µ]+", str(h).lower())}
    head = [x] + [f"{h} ({unit[h]})" if h in unit else h for h in heads]
    body = [[k] + [show(value[k, h], h) if h in form else "; ".join(dict.fromkeys(raw.get((k, h), []))) for h in heads] for k in keys]
    right, foot = [False] + [h in form for h in heads], None
    if a_flag("total"):
        adds = [] if averaged else [h for h in heads if h in form and h not in rates]
        for h in [ys[0]] if series and not adds else [h for h in heads if h in form and h not in adds]:
            print(f"note: no total for '{h}': {'averages do' if averaged else 'a rate or share does'} not add up", file=sys.stderr)
        if adds:
            foot = ["Total"] + [show(total(keys, [h]), h) if h in adds else "" for h in heads]
        if series and adds:
            for k, line in zip(keys, body):
                line.append(show(total([k], adds), adds[0]))
            head, foot, right = head + ["Total"], foot + [show(total(keys, adds), adds[0])], right + [True]
    return head, body, foot, right


def _screen_width(s) -> int:
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


# A header row repeats on every printed page by itself; a footer would too, so the total is taken out of that group.
TABLE_CSS = """.cw-table{border-collapse:collapse;font-variant-numeric:tabular-nums lining-nums}
.cw-table caption{text-align:left;font-weight:600;padding-bottom:.4em}
.cw-table th,.cw-table td{padding:.25em .8em;text-align:left;font-weight:400}
.cw-table .n{text-align:right}
.cw-table thead th{border-bottom:1px solid #8888;font-weight:600}
.cw-table tfoot th,.cw-table tfoot td{border-top:1px solid #8888;font-weight:600}
.cw-table tfoot{display:table-row-group}
"""


def build_table(target, rows, x, ys, series, title, decimals=None):
    """Rows and series columns without an order of their own are ranked by value (--flag keepOrder leaves the file's order);
    --flag total adds sums, never of rates."""
    if target not in ("mermaid", "html", "terminal"):
        raise ValueError(f"table builds for markdown, html and terminal, not '{target}' (cw.py show table --section build)")
    head, body, foot, right = _table_grid(rows, x, ys, series, decimals)
    source = "Source: " + re.sub(r"^source: *", "", _SOURCE, flags=re.I) if _SOURCE else ""
    if target == "html":
        def row(cells, header=False):
            out = ""
            for i, (v, r) in enumerate(zip(cells, right)):
                tag = "th" if header or i == 0 else "td"
                scope = ' scope="col"' if header else ' scope="row"' if i == 0 else ""
                num = ' class="n"' if r else ""
                out += f"<{tag}{scope}{num}>{html.escape(str(v))}</{tag}>"
            return f"<tr>{out}</tr>"
        css = TABLE_CSS + (".cw-table tbody tr:nth-child(even){background:#8881}\n" if len(head) > 7 else "")  # wide rows need a guide
        return "\n".join([f"<style>\n{css}</style>", '<table class="cw-table">'] + ([f"<caption>{html.escape(title)}</caption>"] if title else [])
                         + [f"<thead>{row(head, True)}</thead>", "<tbody>", *map(row, body), "</tbody>"] + ([f"<tfoot>{row(foot)}</tfoot>"] if foot else [])
                         + ["</table>"] + ([f"<p>{html.escape(source)}</p>"] if source else [])) + "\n"
    if target == "terminal":
        every = [head] + body + ([foot] if foot else [])
        wide = [max(_screen_width(r[i]) for r in every) for i in range(len(head))]
        def pad(v, n, to_right):
            gap = " " * (n - _screen_width(v))
            return gap + v if to_right else v + gap
        lines = ["  ".join(map(pad, r, wide, right)).rstrip() for r in every]
        rule = "─" * (sum(wide) + 2 * (len(wide) - 1))
        lines.insert(1, rule)
        if foot:
            lines.insert(-1, rule)
        return "\n".join(([title, ""] if title else []) + lines + (["", source] if source else [])) + "\n"
    if foot:
        body = body + [[f"**{v}**" if v else "" for v in foot]]
    def safe(v):  # a pipe would end the cell and <tag> would vanish; <br> may stay
        return re.sub(r"<(?!br\s*/?>)", "&lt;", re.sub(r"(\\*)\|", r"\1\1\\|", re.sub(r"\s*\n\s*", " ", v)))

    lines = ["| " + " | ".join(map(safe, r)) + " |" for r in [head] + body]
    lines.insert(1, "|" + "|".join("---:" if a else "---" for a in right) + "|")
    return "\n".join(([f"**{title}**", ""] if title else []) + lines + (["", source] if source else [])) + "\n"


def _md_cells(line) -> list[str]:
    """The cells as GitHub cuts them: at every pipe with no backslash right before it, inside backticks too (GFM 4.10)."""
    line = line.strip()
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line[line.startswith("|"):])]
    return cells if cells[-1] else cells[:-1]


def md_tables(lines):
    """Tables of a Markdown file, code samples left out: (index of the header line, header, alignment cells, rows)."""
    lines = [re.sub(r"^\s*(?:> ?)+", "", ln) for ln in lines]  # a quoted table is a table
    i, fence = 0, ""
    while i + 1 < len(lines):
        m = re.match(r"\s*(`{3,}(?=[^`]*$)|~{3,})", lines[i])
        if m:
            fence = "" if fence and m[1].startswith(fence) else fence or m[1]
        elif not fence and "|" in lines[i] and "-|" in re.sub(r"[\s:]", "", lines[i + 1]) + "|" and re.fullmatch(r"\|?(\s*:?-+:?\s*\|)*(\s*:?-+:?)?", lines[i + 1].strip()):
            head, sep = _md_cells(lines[i]), _md_cells(lines[i + 1])
            pad = len(lines[i]) - len(lines[i].lstrip())
            outer = next((ln for ln in reversed(lines[:i]) if ln.strip() and len(ln) - len(ln.lstrip()) < pad), "") if pad > 3 else "-"
            if len(head) == len(sep) and re.match(r"\s*([-*+]|\d+[.)])", outer):  # four spaces outside a list are a code block
                j = i + 2
                while j < len(lines) and "|" in lines[j]:
                    j += 1
                yield i, head, sep, [_md_cells(ln) for ln in lines[i + 2:j]]
                i = j
                continue
        i += 1


def lint_table(head, sep, rows) -> list[tuple]:
    """(column, code, message) for each fault. A number column holds at least 3 numbers, in 4 of 5 filled cells."""
    out = []
    for c, (name, align) in enumerate(zip(head, sep)):
        cells = [(r[c], _cell(r[c])) for r in rows if c < len(r) and not _no_value(r[c])]
        nums = [(t, n) for t, n in cells if n]
        v = [n["v"] for _, n in nums]
        counting = len(steps := {b - a for a, b in zip(v, v[1:])}) == 1 and steps != {0}  # 1, 2, 3 or 0, 10, 20: a scale, not amounts
        if len(nums) < 3 or len(nums) < 0.8 * len(cells) or counting or _is_label(name, [n for _, n in nums], _CODES | _POSITIONS):
            continue
        if not re.fullmatch(r"-+:", align):
            out.append((c, "number-left", f"the numbers of '{name}' are not right-aligned, so their digits do not line up: '---:' in the alignment row, or cw.py lint --fix (Few 2012 p. 171)"))
        nums = [(t, n) for t, n in nums if n["v"]]
        for t, n in nums if len(nums) > 2 else []:  # 546, 37.3, 6.26 is a system (equal digits); a smaller number with fewer decimals is not
            longer = [s for s, m in nums if (m["unit"], m["cur"]) == (n["unit"], n["cur"]) and m["dec"] > n["dec"] and abs(m["v"]) >= abs(n["v"])]
            if longer:
                out.append((c, "mixed-decimals", f"'{t}' and '{longer[0]}' in '{name}': give every number the same decimals, zeros included (Few 2012 p. 171)"))
                break
        units = {n["unit"] for _, n in nums}
        bare = any(not n["unit"] and abs(n["v"]) >= 10 for _, n in nums)
        if len(units) > 1 and any(units <= f for f in _UNIT_FAMILIES + ([_UNIT_FAMILIES[0] | {""}] if bare else [])):
            other = next(t for t, n in nums if n["unit"] != nums[0][1]["unit"])
            out.append((c, "mixed-units", f"'{nums[0][0]}' and '{other}' in '{name}': the eye compares digits, not suffixes; use one unit and name it in the header"))
    return out


def lint_markdown(path, fix=False) -> tuple[list[dict], list[str]]:
    """Findings for every table of a file, and what fix changed: the alignment row, and pipes inside backticks where they
    push text off the end of a row. Every other byte stays."""
    lines = Path(path).read_bytes().decode("utf-8").splitlines(keepends=True)
    out, fixed = [], {"number columns right-aligned": 0, "rows repaired": 0}
    for i, head, sep, rows in md_tables(lines):
        for j, row in enumerate(rows, i + 2):
            if any(row[len(head):]):
                whole = re.sub(r"`[^`]*`", lambda m: re.sub(r"(?<!\\)\|", r"\\|", m[0]), lines[j])
                if fix and len(_md_cells(whole)) == len(head):
                    lines[j], rows[j - i - 2] = whole, _md_cells(whole)
                    fixed["rows repaired"] += 1
                else:
                    out.append({"level": "fail", "code": "lost-cells", "line": j + 1, "message": f"{len(row)} cells for {len(head)} columns, so GitHub drops '{' | '.join(row[len(head):])[:60]}': "
                                "write a pipe inside a cell as \\|, in backticks too (cw.py lint --fix does those)"})
        found = lint_table(head, sep, rows)
        if fix:
            left = {c for c, code, _ in found if code == "number-left"}
            col = iter(range(len(sep)))
            lines[i + 1] = re.sub(r":?-+:?", lambda m: "-" * max(1, len(m[0]) - 1) + ":" if next(col) in left else m[0], lines[i + 1])
            found = [f for f in found if f[1] != "number-left"]
            fixed["number columns right-aligned"] += len(left)
        out += [{"level": "warn", "code": code, "message": msg, "line": i + 1 + (code == "number-left")} for _, code, msg in found]
    if any(fixed.values()):
        Path(path).write_bytes("".join(lines).encode("utf-8"))
    return out, [f"{what}: {n}" for what, n in fixed.items() if n]


def cmd_build(a):
    global _AGG, _Y2, _SOURCE, _FORECAST_FROM, _HIGHLIGHT, _PARTIAL_FROM, _LOG_Y, _FOCUS, _FOCUS_NAMES
    _AGG = a.agg or ("none" if a.chart in _EACH_ROW else "sum")
    if a.chart == "histogram":
        a.y = a.y or a.x
        a.title = a.title or f"Distribution of {a.y}"
    if not a.y and a.target != "d2":
        a.usage(f"{a.chart} needs --y <value column>")
    _PARTIAL_FROM, _LOG_Y = a.partial_from, a.log_y
    _Y2 = a.y2
    _SOURCE, _FORECAST_FROM, _HIGHLIGHT = a.source, a.forecast_from, a.highlight_latest
    given = [o for o, v in (("--source", a.source), ("--forecast-from", a.forecast_from), ("--highlight-latest", a.highlight_latest),
                            ("--partial-from", a.partial_from), ("--log-y", a.log_y)) if v]
    if given and a.target not in ("vega-lite", "docx") and a.chart != "table":
        _note(f"{', '.join(given)} left out: only vega-lite and docx know {'it' if len(given) == 1 else 'them'}; add by hand for other targets")
    if a.png and a.target not in ("matplotlib", "pptx", "xlsx", "docx"):
        _note(f"--png left out: build writes the {a.target} text, `cw.py render --target {a.target} --in <that file> --out {a.png}` draws it")
    _FLAGS.clear()
    _FLAGS.update(a.flag or [])
    cols, rows = read_csv(a.data)
    ys = list(dict.fromkeys(c.strip() for c in a.y.split(",") if c.strip())) if a.chart == "table" and a.y not in cols else [a.y]
    for c in (a.x, *ys, a.series, a.y2, a.weight):
        if c and c not in cols:
            print(f"column '{c}' not in {cols}")
            return 1
    t = a.target
    if a.weight:
        if a.agg or a.chart in _EACH_ROW or a_flag("dataByUrl"):
            raise ValueError("--weight combines the rows of one category: it does not go with --agg, with a chart that draws every row, or with --flag dataByUrl")
        rows = _weighted(rows, a.x, [*ys, *([a.y2] if a.y2 else [])], a.series, a.weight, a.chart == "table")
    elif not a.agg and a.chart in _ONE_VALUE:
        _check_sum(rows, a.x, a.y, a.series, cols)
    rows = _empty_periods(a.chart, t, _in_time(a.chart, rows, a.x, a.y), a.x, a.y, a.series)
    if a.chart == "scatter":  # one "NA" among the numbers made a category of every number
        placed = [r for r in rows if not _no_value(r[a.x])]
        if 0 < len(placed) < len(rows) and (all(_num(r[a.x]) is not None for r in placed) or all(_is_date(r[a.x]) for r in placed)):
            _note(f"{len(rows) - len(placed)} of {len(rows)} rows have no value in '{a.x}' and no place in a scatter plot: left out")
            rows = placed
    _FOCUS, _FOCUS_NAMES = [], list(dict.fromkeys(r[a.series or a.x] for r in rows))
    if a.focus is not None:
        if a.chart not in _FOCUS_CHARTS or (a.chart in ("line", "multi-line", "step", "scatter", "grouped-bar", "stacked-bar") and not a.series):
            raise ValueError(f"--focus colours one series and greys the others: {'add --series' if a.chart in _FOCUS_CHARTS else 'it knows ' + ', '.join(sorted(_FOCUS_CHARTS))}")
        if t not in ("vega-lite", "docx", "chartjs", "quickchart", "matplotlib"):
            _note(f"--focus left out: vega-lite, docx, chartjs, quickchart and matplotlib know it; in {t} give the series '{a.focus}' a colour and the others {REST_COLOUR} by hand")
        else:
            _FOCUS = _focus(_FOCUS_NAMES, a.focus, a.series or a.x)
            for name in _FOCUS:
                if all(_num(r[a.y]) is None for r in rows if r[a.series or a.x] == name):
                    _note(f"--focus {name}: no number in '{a.y}', so nothing of it is drawn")
    if a.chart == "scatter":
        if t in ("echarts", "chartjs", "quickchart", "matplotlib", "pptx", "xlsx", "gsheets") and rows and all(_num(r[a.x]) is None for r in rows):
            _note(f"no number in '{a.x}', so this chart is empty: {t} gets a scatter plot with two axes of numbers here. vega-lite, plotly and observable-plot draw dates and names too")
        _buried(_series_split(rows, a.x, a.y, a.series), t in ("chartjs", "quickchart", "pptx", "xlsx", "gsheets") and not _FOCUS)
    if a.chart == "table":
        text = build_table(t, rows, a.x, ys, a.series, a.title, a.decimals)
    elif t == "mermaid":
        text = build_mermaid(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "vega-lite":
        text = build_vega_lite(a.chart, rows, a.x, a.y, a.series, a.title, a.data)
    elif t == "plotly":
        text = build_plotly(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "chartjs":
        text = build_chartjs(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "matplotlib":
        text = build_matplotlib(a.chart, rows, a.x, a.y, a.series, a.title, a.png)
    elif t == "terminal":
        text = build_terminal(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "echarts":
        text = build_echarts(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "pptx":
        text = build_pptx(a.chart, rows, a.x, a.y, a.series, a.title, a.png)
    elif t == "xlsx":
        text = build_xlsx(a.chart, rows, a.x, a.y, a.series, a.title, a.png)
    elif t == "quickchart":
        text = build_quickchart(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "plantuml":
        text = build_plantuml(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "d2":
        text = build_d2(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "observable-plot":
        text = build_observable_plot(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "gsheets":
        text = build_gsheets(a.chart, rows, a.x, a.y, a.series, a.title)
    elif t == "docx":
        text = build_docx(a.chart, rows, a.x, a.y, a.series, a.title, a.png, a.data)
    elif t == "gdocs":
        print("gdocs has no builder: build a quickchart URL or a vega-lite PNG and follow kb/targets/gdocs.md")
        return 1
    else:
        print(f"unknown target '{t}' (mermaid, vega-lite, plotly, chartjs, matplotlib, terminal, echarts, pptx, xlsx, quickchart, plantuml, d2, observable-plot, gsheets, docx)")
        return 1
    if a.html:
        tpl = HTML_WRAPPERS.get(t)
        if not tpl:
            print("--html applies to vega-lite, plotly, chartjs, echarts, observable-plot and html tables")
            return 1
        text = tpl.format(title=html.escape(a.title or f"{a.y} by {a.x}"), spec=text.strip())
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"wrote {a.out} ({len(text)} chars)")
    else:
        sys.stdout.write(text)


# ---------------------------------------------------------------- render
def _rewrite(path, text):
    """Write a file of the knowledge base with the line ends it already has, on every platform."""
    crlf = path.exists() and b"\r\n" in path.read_bytes()
    with open(path, "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
        f.write(text)


def _which(*names):
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def _why(err):
    """The reason from a renderer's error text: a JavaScript stack trace pushes it out of the last lines."""
    lines = [l for l in err.strip().splitlines() if not re.match(r"\s+at |\S*\.parse(Error)? \(", l)]
    text = "\n".join(lines).strip()
    return text if len(text) <= 800 else text[-800:]


def cmd_render(a):
    src, out = Path(a.infile), Path(a.out)
    ext = out.suffix.lower().lstrip(".")
    before = out.stat().st_mtime_ns if out.exists() else None
    if a.target == "vega-lite":
        try:
            import vl_convert as vlc  # type: ignore
        except ImportError:
            print("vl_convert missing: pip install vl-convert-python")
            return 1
        spec = src.read_text(encoding="utf-8")
        if ext == "svg":
            out.write_text(vlc.vegalite_to_svg(spec), encoding="utf-8")
        elif ext == "png":
            out.write_bytes(vlc.vegalite_to_png(spec, scale=a.scale))
        elif ext == "pdf":
            out.write_bytes(vlc.vegalite_to_pdf(spec))
        elif ext == "html":
            out.write_text(HTML_VL.format(title=out.stem, spec=spec.strip()), encoding="utf-8")
        else:
            print("vega-lite renders svg, png, pdf, html")
            return 1
    elif a.target == "mermaid":
        text = src.read_text(encoding="utf-8")
        m = re.search(r"```mermaid\n(.*?)```", text, re.S)
        mmdc = _which("mmdc", "mmdc.cmd")
        npx = _which("npx", "npx.cmd")
        if mmdc:
            cmd = [mmdc]
        elif npx:
            cmd = [npx, "--yes", "-p", MERMAID_CLI, "mmdc"]
        else:
            print(f"no mmdc and no npx: npm i -g {MERMAID_CLI}")
            return 1
        with tempfile.TemporaryDirectory(prefix="cw-") as d:
            if m:  # the block goes to a folder of its own: x.md may stand beside an x.mmd of the user's
                src = Path(d) / "block.mmd"
                src.write_text(m.group(1), encoding="utf-8")
            r = subprocess.run(cmd + ["-i", str(src), "-o", str(out), "-b", "white"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            print(_why(r.stderr))
            return 1
    elif a.target in ("matplotlib", "pptx", "xlsx", "docx"):
        r = subprocess.run([sys.executable, str(src.resolve())], capture_output=True, text=True, cwd=str(out.parent or "."))
        if r.returncode:
            print(r.stderr.strip()[-800:])
            return 1
    elif a.target in ("plotly", "chartjs", "echarts", "observable-plot"):
        out.write_text(HTML_WRAPPERS[a.target].format(title=out.stem, spec=src.read_text(encoding="utf-8").strip()), encoding="utf-8")
    elif a.target == "d2":
        d2 = _which("d2", "d2.exe")
        if not d2:
            print("no d2 binary: https://d2lang.com/tour/install, or paste the .d2 into https://play.d2lang.com")
            return 1
        r = subprocess.run([d2, str(src), str(out)], capture_output=True, text=True)
        if r.returncode:
            print(r.stderr.strip()[-800:])
            return 1
    elif a.target == "plantuml":
        pu = _which("plantuml", "plantuml.cmd")
        if not pu:
            import base64, zlib
            raw = src.read_text(encoding="utf-8").encode("utf-8")
            url = "https://kroki.io/plantuml/" + (ext or "svg") + "/" + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode()
            print(f"no plantuml on PATH; render via Kroki: {url}")
            return 1
        r = subprocess.run([pu, f"-t{ext}", "-o", str(out.parent.resolve()), str(src)], capture_output=True, text=True)
        if r.returncode:
            print(r.stderr.strip()[-800:])
            return 1
        made = out.parent / f"{src.stem}.{ext}"  # plantuml names the picture after the source, in the folder of -o
        if made.exists() and made != out:
            made.replace(out)
    else:
        print("render targets: vega-lite, mermaid, matplotlib, pptx, xlsx, docx, plotly, chartjs, echarts, observable-plot, d2, plantuml")
        return 1
    if not out.exists():
        print(f"render produced no file at {out}")
        return 1
    if out.stat().st_mtime_ns == before:
        print(f"render did not write {out}: the file there is from an earlier run")
        return 1
    print(f"wrote {out} ({out.stat().st_size} bytes)")


def cmd_doctor(a):
    info = {"python": sys.version.split()[0], "platform": sys.platform, "plugin_root": str(ROOT)}
    for mod in ("vl_convert", "matplotlib", "plotly", "altair", "pptx", "openpyxl"):
        try:
            m = __import__(mod)
            info[mod] = getattr(m, "__version__", "present")
        except Exception:
            info[mod] = None
    info["mmdc"] = _which("mmdc", "mmdc.cmd")
    info["node"] = _which("node")
    info["npx"] = _which("npx", "npx.cmd")
    info["kb_charts"] = len(list(CHARTS.glob("*.md")))
    info["kb_targets"] = len(list(TARGETS.glob("*.md")))
    info["advice"] = []
    if not info["vl_convert"]:
        info["advice"].append("pip install vl-convert-python  (Vega-Lite -> PNG/SVG without a browser)")
    if not info["mmdc"] and not info["npx"]:
        info["advice"].append(f"install Node, then npm i -g {MERMAID_CLI}  (only needed to rasterize Mermaid)")
    if not info["matplotlib"]:
        info["advice"].append("pip install matplotlib  (static charts; optional)")
    print(json.dumps(info, indent=1))


# ---------------------------------------------------------------- authoring
CHART_STUB = """---
name: {name}
slug: {slug}
aliases: []
family: {family}
also: []
question: TODO one line, the question this chart answers
shapes: [{shapes}]
goals: [TODO]
max_series: 0
max_categories: 0
evidence: medium
popularity: niche
status: experimental
support:
{support}
added: {today}
last_verified: {today}
sources: []
---

# {name}

## When to use

- TODO

## When not to use

- TODO

## Substitutes

- TODO

## Evidence

- TODO (cite; say how strong)

## Accessibility

- TODO

## Build

{build}## Notes

- {today}: created by `cw.py new-chart`.
"""


def cmd_new_chart(a):
    p = CHARTS / f"{a.slug}.md"
    if p.exists() and not a.force:
        print(f"{p} exists (use --force)")
        return 1
    tg = list(targets().keys()) or ["mermaid", "vega-lite", "plotly", "chartjs", "matplotlib"]
    support = "\n".join(f"  {t}: none" for t in tg)
    build = "".join(f"### {t}\n\nTODO\n\n" for t in tg)
    shapes = ", ".join(f'"{s}"' for s in (a.shapes or ["n,q"]))
    p.write_text(CHART_STUB.format(name=a.name, slug=a.slug, family=a.family, shapes=shapes, support=support, build=build, today=TODAY), encoding="utf-8")
    print(f"wrote {p}; fill the TODOs, then cw.py validate && cw.py index")


TARGET_STUB = """---
name: {name}
slug: {slug}
kind: {kind}
renders_in: []
version_checked: "TODO"
last_verified: {today}
renderer: none
sources: []
---

# {name}

## What it can draw

| chart | support | note |
|---|---|---|
| TODO | native | |

## Syntax essentials

TODO

## Limits

TODO

## Render

TODO

## Notes

- {today}: created by `cw.py new-target`. Add a `{slug}:` line to every chart's `support:` map (cw.py validate lists the gaps).
"""


def cmd_new_target(a):
    p = TARGETS / f"{a.slug}.md"
    if p.exists() and not a.force:
        print(f"{p} exists (use --force)")
        return 1
    p.write_text(TARGET_STUB.format(name=a.name, slug=a.slug, kind=a.kind, today=TODAY), encoding="utf-8")
    print(f"wrote {p}")


def cmd_note(a):
    p = CHARTS / f"{a.slug}.md"
    if not p.exists():
        p = TARGETS / f"{a.slug}.md"
    if not p.exists():
        print(f"no chart or target '{a.slug}'")
        return 1
    text = p.read_text(encoding="utf-8")
    entry = f"- {TODAY}: {a.text.strip()}"
    if "## Notes" in text:
        text = text.rstrip("\n") + "\n" + entry + "\n"
    else:
        text = text.rstrip("\n") + "\n\n## Notes\n\n" + entry + "\n"
    _rewrite(p, text)
    print(f"noted in {p.name}: {entry}")


def cmd_tested(a):
    """Record that a target was tested on a platform: appends to `tested:` in the target frontmatter and a dated note."""
    p = TARGETS / f"{a.slug}.md"
    if not p.exists():
        print(f"no target '{a.slug}'")
        return 1
    text = p.read_text(encoding="utf-8")
    entry = f"{a.platform} {TODAY}: {a.text.strip()}"
    if re.search(r"^tested: untested\s*$", text, re.M):
        text = re.sub(r"^tested: untested\s*$", f"tested:\n  - {entry}", text, count=1, flags=re.M)
    elif re.search(r"^tested:\s*$", text, re.M):
        text = re.sub(r"^tested:\s*$", f"tested:\n  - {entry}", text, count=1, flags=re.M)
    else:
        print(f"{p.name} has no tested: block; add one by hand")
        return 1
    text = text.rstrip("\n") + f"\n- {TODAY}: tested on {a.platform}: {a.text.strip()}\n"
    _rewrite(p, text)
    print(f"recorded in {p.name}: {entry}; run cw.py index")


def cmd_targets(a):
    for slug, t in targets().items():
        tested = t.get("tested")
        flag = "untested" if tested in (None, "untested", []) else f"tested x{len(tested) if isinstance(tested, list) else 1}"
        print(f"{slug:16} {str(t.get('kind')):9} {flag:10} {t.get('name')}  [{t.get('renderer')}]")


# ---------------------------------------------------------------- lint
_CATEGORICAL = {"category10", "category20", "category20b", "category20c", "tableau10", "tableau20", "accent", "dark2",
                "paired", "pastel1", "pastel2", "set1", "set2", "set3", "observable10"}


def _hex_rgb(c):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})", str(c).strip())
    if not m:
        return None
    h = m.group(1)
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _lstar(rgb):
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return 116 * y ** (1 / 3) - 16 if y > 0.008856 else 903.3 * y


def _hue(rgb):
    mx, mn = max(rgb), min(rgb)
    if mx - mn < 0.15:
        return None
    r, g, b = rgb
    d = mx - mn
    h = ((g - b) / d) % 6 if mx == r else (b - r) / d + 2 if mx == g else (r - g) / d + 4
    return h * 60


_SMALL_MARKS = {"point", "circle", "square", "line", "rule", "tick", "trail", "text"}
_AREA_MARKS = {"bar", "area", "rect", "arc", "geoshape"}


def _contrast(a, b):
    def y(rgb):
        lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    hi, lo = sorted((y(a), y(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _sat(rgb):
    mx = max(rgb)
    return 0 if mx == 0 else (mx - min(rgb)) / mx


def _even_steps(labels) -> bool:
    """Dates or quarters with the same step throughout (years, months, days): a category axis then draws the gaps as they are."""
    at = [int(v[:4]) * 4 + int(v[-1]) if re.fullmatch(r"\d{4}-Q[1-4]", v) else _days(v) for v in (str(v).strip() for v in labels)]
    if None in at:
        return False
    at = sorted(set(at))
    steps = [b - a for a, b in zip(at, at[1:])]
    return bool(steps) and max(steps) <= 1.15 * min(steps)  # months differ by up to 31 against 28 days


def lint_vega_lite(spec: dict) -> list[dict]:
    """Integrity checks on a Vega-Lite spec (Tufte 2001 ch. 2, 5, 9; Munzner 2014 ch. 5, 6, 10).
    fail = the chart misstates the data; warn = a style rule or a threshold the reader set, not the book."""
    out = []

    def add(level, code, msg):
        out.append({"level": level, "code": code, "message": msg})

    m = spec.get("mark")
    mark = m.get("type") if isinstance(m, dict) else m
    enc = spec.get("encoding") or {}
    values = _inline_rows(spec)
    cfg = spec.get("config") or {}
    x, y, col = enc.get("x") or {}, enc.get("y") or {}, enc.get("color") or {}
    # lie factor (Tufte ch. 2, p. 57): bar or area lengths that do not start at zero
    for ax in (y, x):
        f = ax.get("field")
        sc = ax.get("scale") or {}
        if mark in ("bar", "area") and ax.get("type") == "quantitative" and f and values and (sc.get("zero") is False or sc.get("domain")):
            nums = [v for v in (_num(r.get(f)) for r in values) if v is not None and v > 0]
            if len(nums) >= 2 and max(nums) > min(nums):
                lo, hi = min(nums), max(nums)
                dom = sc.get("domain")
                d0 = _num(dom[0]) if isinstance(dom, list) and dom and _num(dom[0]) is not None else lo * 0.9
                lf = (((hi - lo) / (lo - d0)) / ((hi - lo) / lo)) if lo - d0 > 0 else float("inf")
                if not 0.95 <= lf <= 1.05:
                    add("fail", "lie-factor", f"{mark} lengths on '{f}' do not start at zero: lie factor {lf:.2f} (keep 0.95-1.05; set scale.zero true)")
    # uneven time (Tufte ch. 2): dates on an ordinal or nominal axis are drawn evenly spaced
    for name, ax in (("x", x), ("y", y)):
        f = ax.get("field")
        if f and ax.get("type") in ("ordinal", "nominal") and not ax.get("timeUnit") and values:
            vals = {str(r.get(f, "")) for r in values}
            if all(_is_time(v) for v in vals) and len(vals) >= 3 and not _even_steps(vals):
                add("fail", "uneven-time", f"{name} '{f}' holds dates but is typed {ax.get('type')}: unequal gaps are drawn equal; "
                    + ("add the missing quarters with null as the value" if any("Q" in v for v in vals) else
                       "groups of bars need this axis, so say so in the text, or use lines on a time scale" if enc.get(name + "Offset") else "use type temporal"))
    # area scale (Tufte ch. 2, pp. 69-71): Vega-Lite size is area already; squaring it again inflates
    ssc = (enc.get("size") or {}).get("scale") or {}
    if ssc.get("type") == "pow" and (ssc.get("exponent") or 1) >= 2:
        add("fail", "area-scale", "size scale squares the value, so area grows with its square: drop the pow scale")
    # expressiveness (Munzner ch. 5, p. 99; ch. 10, p. 224)
    scheme = (col.get("scale") or {}).get("scheme")
    scheme = scheme.get("name") if isinstance(scheme, dict) else scheme
    if col.get("type") in ("ordinal", "quantitative") and str(scheme or "").lower() in _CATEGORICAL:
        add("warn", "hue-for-order", f"ordered field '{col.get('field')}' on categorical scheme {scheme}: hue has no order; use a light-to-dark ramp")
    if col.get("type") == "nominal" and scheme and str(scheme).lower() not in _CATEGORICAL:
        add("warn", "false-order", f"category field '{col.get('field')}' on ramp {scheme}: categories get a qualitative palette")
    # integral channels (Munzner sec. 5.5.4, 10.2.4): colour and opacity on two fields fuse
    op = enc.get("opacity") or {}
    if col.get("field") and op.get("field") and col.get("field") != op.get("field"):
        add("warn", "integral-channels", f"'{col.get('field')}' on colour and '{op.get('field')}' on opacity fuse into one read; move one to position or a facet")
    # colour budget (Munzner ch. 10, p. 226): background and default grey count too
    rng = [c for c in ((col.get("scale") or {}).get("range") or []) if isinstance(c, str)]
    n_cat = len({r.get(col["field"]) for r in values}) if col.get("field") and col.get("type") == "nominal" and values else len(rng)
    if len(rng) >= n_cat:
        n_cat = len(set(rng)) or n_cat  # one grey for all but one series is one colour more, not ten
    if n_cat + 2 > 12:
        add("warn", "colour-budget", f"{n_cat} hues plus background and grey exceed about 12 distinguishable colours: fold to Other or facet")
    rgbs = [c for c in (_hex_rgb(c) for c in rng) if c]
    if len(rgbs) >= 2:
        h0, h1 = _hue(rgbs[0]), _hue(rgbs[1])
        red = lambda h: h is not None and (h < 25 or h > 335)
        green = lambda h: h is not None and 75 < h < 165
        if (red(h0) and green(h1)) or (green(h0) and red(h1)):
            add("warn", "red-green-pair", "the first two series differ as red against green, which colour-blind readers lose (Tufte ch. 9, p. 183): use blue against orange")
        ls = sorted(_lstar(c) for c in dict.fromkeys(map(tuple, rgbs)))
        close = [b - a for a, b in zip(ls, ls[1:]) if b - a < 10]
        if close:
            add("warn", "grey-collapse", f"range colours {min(close):.1f} L* apart merge in greyscale (Munzner ch. 6, p. 140; 10 L* is a reader-set threshold)")
    # Ware 2012 ch. 3-4: small marks need 3:1 luminance contrast with the ground (pp. 82, 123); large fills light
    # and low-saturation (p. 125); the spectrum is not ordered (pp. 128-131)
    bg = _hex_rgb(cfg.get("background") or "#ffffff")
    stroked = isinstance(m, dict) and m.get("stroke")
    if bg and mark in _SMALL_MARKS and not stroked:
        low = [c for c, rgb in zip(rng, (_hex_rgb(c) for c in rng)) if rgb and _contrast(rgb, bg) < 3]
        if low:
            add("warn", "low-contrast-mark", f"{', '.join(low)} under 3:1 luminance contrast with the background (Ware 2012 p. 82): darken, or outline the marks in a contrasting stroke (p. 123)")
    if mark in _AREA_MARKS and any(_sat(c) > 0.85 and _lstar(c) < 50 for c in rgbs):
        add("warn", "heavy-fill", "large areas in dark saturated colour: use light low-saturation fills and keep saturation for small marks (Ware 2012 p. 125; thresholds reader-set)")
    if str(scheme or "").lower() in ("rainbow", "sinebow", "turbo"):
        add("warn", "rainbow-scale", f"scheme {scheme} is not ordered in lightness and bands into false steps (Ware 2012 pp. 128-131): use a lightness-monotonic scale such as viridis, unless the audience's convention demands a spectrum")
    # heavy grid (Tufte ch. 5, p. 112; ch. 9, p. 186)
    acfg = cfg.get("axis") or {}
    g = _hex_rgb(acfg["gridColor"]) if acfg.get("gridColor") else None
    if acfg.get("grid") is not False and g and _lstar(g) < 80:
        add("warn", "heavy-grid", f"gridColor {acfg['gridColor']} is darker than about #ccc: keep grids thin and light (reader-set threshold)")
    sw = m.get("strokeWidth") if isinstance(m, dict) else None
    if acfg.get("gridWidth") and acfg["gridWidth"] >= (sw or 2):
        add("warn", "heavy-grid", "grid lines as thick as the data line: the data stroke stays heaviest")
    # small data (Tufte ch. 1, p. 56)
    nq = sum(1 for r in values for v in r.values() if _num(v) is not None)
    if values and nq <= 20 and not any(u[0] in ("line", "area") for u in _units(spec)):
        add("warn", "small-data", f"{nq} numbers: a sorted table may read better (cw.py build --chart table) unless the question is a trend or shape (reader-set threshold)")
    # compared with what (Tufte ch. 2, pp. 74-75)
    if mark == "line" and not col.get("field") and 0 < len(values) < 5:
        add("warn", "no-comparison", f"one series of {len(values)} points: add an earlier period, a peer, a target or a note")
    t = spec.get("title")
    t = t.get("text") if isinstance(t, dict) else t
    if isinstance(t, str) and len(re.sub(r"[^A-Za-z]", "", t)) > 3 and t.upper() == t:
        add("warn", "all-caps", "all-caps title: use sentence case (Tufte ch. 9, p. 183)")
    w, h = spec.get("width"), spec.get("height")
    if isinstance(w, (int, float)) and isinstance(h, (int, float)) and x.get("type") == "temporal" and h > w:
        add("warn", "tall-timeseries", "time series taller than wide: about 1.5 wide to 1 tall unless the data set the shape (Tufte ch. 9, p. 190)")
    vision = lint_colour_vision(spec)
    if vision:  # it names the colours, so it takes the place of the hue test above
        out = [f for f in out if f["code"] != "red-green-pair"]
    return out + vision + lint_book_rules(spec) + lint_round7(spec)


# Red-green colour blindness: each colour as protanopes and deuteranopes see it (Machado, Oliveira and Fernandes 2009,
# DOI 10.1109/TVCG.2009.113, severity 1.0, on linear RGB), compared by OKLab distance (Ottosson 2020). The idea to test
# every pair is from evident-charts by Randy Olson (MIT, https://github.com/rhiever/evident-charts).
_CVD = (((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
        ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)))
# What Vega draws for a named categorical scheme; tableau10 is the default. accent to set3 are ColorBrewer's: colour
# specifications and designs developed by Cynthia Brewer (http://colorbrewer.org/).
_SCHEME_HEX = {
    "tableau10": "4c78a8f58518e4575672b7b254a24beeca3bb279a2ff9da69d755dbab0ac",
    "category10": "1f77b4ff7f0e2ca02cd627289467bd8c564be377c27f7f7fbcbd2217becf",
    "observable10": "4269d0efb118ff725c6cc5b03ca951ff8ab7a463f297bbf59c6b4e9498a0",
    "accent": "7fc97fbeaed4fdc086ffff99386cb0f0027fbf5b17666666",
    "dark2": "1b9e77d95f027570b3e7298a66a61ee6ab02a6761d666666",
    "paired": "a6cee31f78b4b2df8a33a02cfb9a99e31a1cfdbf6fff7f00cab2d66a3d9affff99b15928",
    "pastel1": "fbb4aeb3cde3ccebc5decbe4fed9a6ffffcce5d8bdfddaecf2f2f2",
    "pastel2": "b3e2cdfdcdaccbd5e8f4cae4e6f5c9fff2aef1e2cccccccc",
    "set1": "e41a1c377eb84daf4a984ea3ff7f00ffff33a65628f781bf999999",
    "set2": "66c2a5fc8d628da0cbe78ac3a6d854ffd92fe5c494b3b3b3",
    "set3": "8dd3c7ffffb3bebadafb807280b1d3fdb462b3de69fccde5d9d9d9bc80bdccebc5ffed6f"}
_SECOND_CUE = ("x", "y", "xOffset", "yOffset", "theta", "radius", "shape", "strokeDash", "row", "column", "facet", "text")


def _oklab(lin) -> tuple:
    r, g, b = lin
    l, m, s = ((a * r + c * g + d * b) ** (1 / 3) for a, c, d in (
        (0.4122214708, 0.5363325363, 0.0514459929), (0.2119034982, 0.6806995451, 0.1073969566), (0.0883024619, 0.2817188376, 0.6299787005)))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _merged_pairs(rgbs) -> list[tuple]:
    """Index pairs that red-green colour blindness makes hard to tell apart: under 0.05 in OKLab, and at most half of what
    others see. The cut-offs are reader-set, on ColorBrewer's own labels: all 44 schemes it marks unsafe have such a pair, none
    of the 183 it marks safe."""
    lin = [[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb] for rgb in rgbs]
    seen = [[_oklab([min(1, max(0, sum(a * b for a, b in zip(row, c)))) for row in m]) for c in lin] for m in _CVD]
    full = [_oklab(c) for c in lin]
    out = []
    for i in range(len(rgbs)):
        for j in range(i + 1, len(rgbs)):
            near = min(math.dist(view[i], view[j]) for view in seen)
            if near < 0.05 and near <= math.dist(full[i], full[j]) / 2:
                out.append((i, j))
    return out


def lint_colour_vision(spec: dict) -> list[dict]:
    """red-green-pair: colours that merge for colour-blind readers where nothing else tells the categories apart."""
    rows, units = _all_values(spec), list(_units(spec))
    facet = spec.get("facet") if isinstance(spec.get("facet"), dict) else {}
    told = {f["field"] for f in (facet, facet.get("row"), facet.get("column")) if isinstance(f, dict) and isinstance(f.get("field"), str)}
    for _, _, enc in units:
        told |= {enc[k]["field"] for k in _SECOND_CUE if isinstance(enc.get(k), dict) and isinstance(enc[k].get("field"), str)}
    default = (spec.get("config") or {}).get("range")
    default = (default.get("category") if isinstance(default, dict) else None) or "tableau10"
    for _, _, enc in units:
        for ch in ("color", "fill", "stroke"):
            c = enc.get(ch)
            if not isinstance(c, dict) or not isinstance(c.get("field"), str) or c["field"] in told or ("scale" in c and c["scale"] is None):
                continue
            sc = c["scale"] if isinstance(c.get("scale"), dict) else {}
            kind = c.get("type") or ("quantitative" if c.get("aggregate") or c.get("bin") else "nominal")
            names = {str(r[c["field"]]) for r in rows if r.get(c["field"]) is not None}
            domain = sc["domain"] if isinstance(sc.get("domain"), list) else None
            pal = sc.get("range") or sc.get("scheme") or (default if kind == "nominal" else None)
            pal = pal.get("name", pal.get("scheme")) if isinstance(pal, dict) else pal
            if isinstance(pal, str):
                h = _SCHEME_HEX.get(pal.lower(), "") if domain or names else ""  # rows behind a url: how many colours show is unknown
                pal = ["#" + h[i:i + 6] for i in range(0, len(h), 6)]
            if not isinstance(pal, list) or not pal:
                continue
            if kind in ("nominal", "ordinal") and domain:  # the colours of the categories that have rows
                pal = [pal[i % len(pal)] for i, v in enumerate(domain) if not names or str(v) in names]
            elif kind in ("nominal", "ordinal") and names:
                pal = pal[:len(names)]
            pal = list(dict.fromkeys(p for p in pal if isinstance(p, str) and _hex_rgb(p)))
            bad = _merged_pairs([_hex_rgb(p) for p in pal])
            if bad:
                more = f" (and {len(bad) - 1} more pairs)" if len(bad) > 2 else " (and 1 more pair)" if len(bad) == 2 else ""
                return [{"level": "warn", "code": "red-green-pair", "message": f"{pal[bad[0][0]]} and {pal[bad[0][1]]}{more} look alike to readers with red-green colour blindness, "
                         f"and only colour tells '{c['field']}' apart: label the marks, add a shape or strokeDash, or use the Okabe-Ito colours (Tufte ch. 9, p. 183; Machado et al. 2009)"}]
    return []


# Book rules (Cairo 2013; Knaflic, Cisneros and Velez 2024; Engebretsen and Kennedy 2020). All warnings:
# practitioner and small-sample sources, so nothing here fails a build.
_RATE = {"per", "rate", "rates", "pct", "percent", "percentage", "share", "capita", "density", "ratio", "proportion",
         "avg", "average", "mean", "median", "index", "normalized", "prevalence", "incidence", "pc"}
_COUNTS = {"count", "counts", "cases", "deaths", "crimes", "crime", "incidents", "accidents", "people", "persons", "residents",
           "users", "visitors", "number", "n", "num", "total", "arrests", "births", "patients", "students", "customers",
           "households", "infections", "fatalities", "victims", "homicides", "complaints"}
_PLACES = {"country", "countries", "state", "states", "region", "regions", "city", "cities", "county", "counties", "province",
           "provinces", "district", "districts", "nation", "nations", "territory", "borough", "municipality", "zip", "postcode",
           "school", "schools", "hospital", "hospitals", "neighborhood", "neighbourhood", "ward", "location", "place", "group",
           "groups", "department", "continent", "area", "metro"}
_FORECAST_NAME = {"forecast", "forecasted", "projected", "projection", "predicted", "prediction"}
_ORDERED_LABEL = re.compile(r"^\s*([<>]?\s*\d|q[1-4]\b|h[12]\b|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|(mon|tue|wed|thu|fri|sat|sun)"
                            r"|(strongly|somewhat|very|low|medium|high|neutral|never|rarely|sometimes|often|always|poor|fair|good"
                            r"|excellent|small|large|none|agree|disagree|under|over)"
                            r"|(week|day|month|quarter|year|round|phase|stage|step|level|grade|wave|sprint|period|chapter)\s*\d)", re.I)
_CAVEAT = re.compile(r"\b(notes?|caveats?|estimated?|estimates|incomplete|uncertain|uncertainty|provisional|preliminary|partial"
                     r"|revised|unreliable|missing)\b", re.I)


def _name_tokens(name) -> set:
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(name or ""))
    return set(re.findall(r"[a-z]+|%", s.lower()))


def _units(spec, parent_enc=None):
    """Every view in a spec (top level, layers, facet or repeat inner spec) as (mark type, mark dict, merged encoding)."""
    enc = {**(parent_enc or {}), **(spec.get("encoding") or {})}
    m = spec.get("mark")
    if m is not None:
        yield (m.get("type") if isinstance(m, dict) else m), (m if isinstance(m, dict) else {}), enc
    for sub in spec.get("layer") or []:
        if isinstance(sub, dict):
            yield from _units(sub, enc)
    if isinstance(spec.get("spec"), dict):
        yield from _units(spec["spec"], enc)


def _inline_rows(spec) -> list:
    """The rows written into a spec. Vega-Lite reads a bare 12 as {"data": 12}; CSV text and nested JSON are not looked into."""
    v = (spec.get("data") or {}).get("values")
    return [r if isinstance(r, dict) else {"data": r} for r in v] if isinstance(v, list) else []


def _all_values(spec) -> list:
    rows = _inline_rows(spec)
    for sub in (spec.get("layer") or []) + ([spec["spec"]] if isinstance(spec.get("spec"), dict) else []):
        if isinstance(sub, dict):
            rows += _all_values(sub)
    return [r for r in rows if isinstance(r, dict)]


def _visible_text(spec, rows) -> str:
    """Text a reader sees in the rendered image: titles, subtitles, axis and legend titles, text marks."""
    bits = []

    def title_bits(t):
        if isinstance(t, dict):
            for k in ("text", "subtitle"):
                title_bits(t.get(k))
        elif isinstance(t, list):
            bits.extend(str(x) for x in t)
        elif t:
            bits.append(str(t))

    def walk(s):
        title_bits(s.get("title"))
        for ch in (s.get("encoding") or {}).values():
            if not isinstance(ch, dict):
                continue
            for k in ("axis", "legend", "header"):
                if isinstance(ch.get(k), dict):
                    title_bits(ch[k].get("title"))
            if "title" in ch:
                title_bits(ch.get("title"))
            elif ch.get("field"):
                bits.append(str(ch["field"]))  # the default axis or legend title is the field name
        m = s.get("mark")
        tm = m.get("type") if isinstance(m, dict) else m
        if tm == "text":
            if isinstance(m, dict) and m.get("text"):
                title_bits(m["text"])
            te = (s.get("encoding") or {}).get("text") or {}
            for k in ("value", "datum"):
                if te.get(k):
                    title_bits(te[k])
            if te.get("field"):
                bits.extend(str(r.get(te["field"], "")) for r in rows)
        for sub in (s.get("layer") or []) + ([s["spec"]] if isinstance(s.get("spec"), dict) else []):
            if isinstance(sub, dict):
                walk(sub)
    walk(spec)
    return " ".join(bits)


def lint_book_rules(spec: dict) -> list[dict]:
    out = []

    def add(code, msg):
        if not any(f["code"] == code for f in out):
            out.append({"level": "warn", "code": code, "message": msg})

    rows = _all_values(spec)
    units = list(_units(spec))
    seen = _visible_text(spec, rows)
    raw = json.dumps(spec)
    cfg = spec.get("config") or {}
    for mark, mdict, enc in units:
        x, y = enc.get("x") or {}, enc.get("y") or {}
        # line-over-categories (Knaflic et al. 2024 ch. 2): a line joins things that have no order
        if mark in ("line", "trail") and x.get("type") == "nominal" and x.get("field") and not x.get("timeUnit"):
            labels = {str(r.get(x["field"], "")) for r in rows}
            if labels and not all(_is_time(v) or _num(v) is not None or _ORDERED_LABEL.match(v) for v in labels):
                add("line-over-categories", f"line joins the categories of '{x['field']}', which have no order: use bars or a dot plot, a dumbbell for two dates, a slope chart for change (Knaflic et al. 2024 ch. 2)")
        for at, by in (("x", "xOffset"), ("y", "yOffset")):
            if mark == "bar" and enc.get(by) and (enc.get(at) or {}).get("type") in ("temporal", "quantitative") and not {"timeUnit", "bin"} & set(enc[at]):
                add("offset-on-scale", f"{by} does nothing on a {enc[at]['type']} axis, and the groups are drawn as one stack: make '{enc[at].get('field')}' ordinal")
        # unsorted-bars (Knaflic et al. 2024 ch. 5): categories in alphabetical order hide the ranking
        if mark == "bar" and not enc.get("xOffset") and not enc.get("yOffset"):
            for cat, val in ((x, y), (y, x)):
                if cat.get("type") == "nominal" and val.get("type") == "quantitative" and cat.get("field") and "sort" not in cat:
                    colour = (enc.get("color") or {}).get("field")
                    labels = list(dict.fromkeys(str(r.get(cat["field"], "")) for r in rows))
                    if (not colour or colour == cat["field"]) and len(labels) > 5 and not all(_ORDERED_LABEL.match(v) or _is_time(v) for v in labels):
                        add("unsorted-bars", f"{len(labels)} categories of '{cat['field']}' in default (alphabetical) order: sort by the value the message is about, e.g. \"sort\": \"-{'y' if cat is x else 'x'}\" (Knaflic et al. 2024 ch. 5; the 5-category threshold is reader-set)")
        # not-normalized (Cairo 2013 ch. 2): raw counts compared across places or groups of unequal size
        quant = [c for c in (x, y, enc.get("color") or {}) if c.get("type") == "quantitative" and c.get("field")]
        place = any(_name_tokens(c.get("field")) & _PLACES for c in (x, y, enc.get("color") or {}) if c.get("type") == "nominal") or mark == "geoshape"
        if mark in ("bar", "geoshape", "circle", "point") and place:
            for c in quant:
                t = _name_tokens(c.get("field"))
                tt = _name_tokens(c.get("title") or (c.get("axis") or {}).get("title") or "")
                if t & _COUNTS and not (t | tt) & _RATE and "%" not in str(c.get("title") or ""):
                    add("not-normalized", f"'{c['field']}' looks like a raw count compared across places or groups of unequal size: divide by population (per 100,000, per capita, share) and say per what in the axis title (Cairo 2013 ch. 2; name-based heuristic)")
        # legend-single-series (Knaflic et al. 2024 ch. 4)
        for ch in ("color", "fill", "stroke", "shape"):
            c = enc.get(ch) or {}
            if c.get("field") and c.get("type") in ("nominal", "ordinal") and not ("legend" in c and c["legend"] is None) and rows:
                if len({str(r.get(c["field"])) for r in rows if c["field"] in r}) == 1:
                    add("legend-single-series", f"a legend for one series ('{c['field']}'): drop it and name the series in the title or axis title (Knaflic et al. 2024 ch. 4)")
        # angled-tick-labels (Knaflic et al. 2024 ch. 4, 11)
        ang = (x.get("axis") or {}).get("labelAngle") if isinstance(x.get("axis"), dict) else None
        for k in ("axisX", "axis"):
            if ang is None and isinstance(cfg.get(k), dict):
                ang = cfg[k].get("labelAngle")
        if isinstance(ang, (int, float)) and ang % 180 != 0:
            add("angled-tick-labels", f"x labels at {ang} degrees are slow to read: shorten them, use a two-level date axis (months, then the year once), or swap to horizontal bars (Knaflic et al. 2024 ch. 4, 11)")
        # log-axis-unexplained (Tonnessen 2020 in Engebretsen and Kennedy 2020 ch. 12; n = 18)
        for c in (x, y, enc.get("color") or {}):
            if (c.get("scale") or {}).get("type") == "log" and not re.search(r"\blog|doubl|tenfold|ten-fold|\btimes\b|×|x ?10|orders? of magnitude|multipl", seen, re.I):
                add("log-axis-unexplained", f"log scale on '{c.get('field')}' with no words saying so: general readers misread log axes; avoid it for them, or put 'log scale, each gridline is 10 times the last' in the axis title or subtitle (Engebretsen and Kennedy 2020 ch. 12)")
        # caveat-in-tooltip-only (Engebretsen and Kennedy 2020 ch. 5, 12): notes behind hover go unread
        tip = enc.get("tooltip")
        tips = [t for t in (tip if isinstance(tip, list) else [tip]) if isinstance(t, dict)]
        if tips:
            used = {c.get("field") for k, c in enc.items() if k != "tooltip" and isinstance(c, dict)}
            words = [str(t.get("title") or "") + " " + str(t.get("field") or "") for t in tips]
            words += [str(r.get(t["field"], "")) for t in tips if t.get("field") and t["field"] not in used for r in rows]
            if _CAVEAT.search(" ".join(words)) and not _CAVEAT.search(seen):
                add("caveat-in-tooltip-only", "a caveat (note, estimate, provisional, incomplete) appears only in the tooltip: put it in the subtitle or a caption line, since hover text is rarely read and never travels with an image (Engebretsen and Kennedy 2020 ch. 5, 12)")
    # forecast-as-actual (Knaflic et al. 2024 ch. 7): projections drawn like observations
    fc = None
    for r in rows:
        for k, v in r.items():
            if _name_tokens(k) & _FORECAST_NAME:
                fc = k
            elif isinstance(v, str) and re.search(r"\b(forecasts?|projected|projections?|predicted|predictions?|estimated?)\b", v, re.I):
                if len({str(q.get(k)) for q in rows}) >= 2:
                    fc = k
        if fc:
            break
    if fc and units and any(mk in ("line", "area", "trail", "bar", "point") for mk, _, _ in units) and "strokeDash" not in raw \
            and not any((e.get("opacity") or {}).get("field") or (e.get("opacity") or {}).get("condition") for _, _, e in units):
        add("forecast-as-actual", f"'{fc}' marks forecast values but nothing draws them differently: dash the forecast line (strokeDash), lighten or hollow its marks, and label it 'forecast' (Knaflic et al. 2024 ch. 7; cw.py build --forecast-from)")
    # source-in-image (Engebretsen and Kennedy 2020 ch. 11): charts travel without their page
    if units and not re.search(r"\bsource|\bdata:|\bdata from|©|\bcredit", seen, re.I):
        add("source-in-image", "no source line in the image: add 'Source: X, year' as subtitle or footer (cw.py build --source), since charts are shared without their page (Engebretsen and Kennedy 2020 ch. 11)")
    return out


# Round 7 book rules (Few 2006; Knaflic 2015; Cairo 2019; Abbott 2024). All warnings: the thresholds are the
# readers' or the authors' rules of thumb, so none fails a build.
_NO_ZERO = {"temp", "temperature", "celsius", "fahrenheit", "expectancy", "ph", "iq", "elevation"}
_COVERAGE = re.compile(r"\d+ ?%|\binterval|\bci\b|percentile|quantile|\bmin\b|\bmax\b|range|standard (deviation|error)|\bsd\b|\bse\b|spread", re.I)


def _days(v):
    m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?([T ].*)?", str(v).strip())
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)).toordinal()
    except ValueError:
        return None


def _shares_a_place(rows, enc, field) -> bool:
    """Whether two colours stand in one bar. A bar each, one of them coloured, touches nothing."""
    axes = [e for e in (enc.get("x"), enc.get("y")) if isinstance(e, dict) and isinstance(e.get("field"), str)]
    if any(e["field"] == field for e in axes):
        return False
    at = [e["field"] for e in axes if e.get("type") != "quantitative"]
    return not at or len({(*(str(r.get(f)) for f in at), str(r.get(field))) for r in rows}) > len({tuple(str(r.get(f)) for f in at) for r in rows})


def lint_round7(spec: dict) -> list[dict]:
    out = []

    def add(code, msg):
        if not any(f["code"] == code for f in out):
            out.append({"level": "warn", "code": code, "message": msg})

    rows = _all_values(spec)
    seen = _visible_text(spec, rows)
    cfg = spec.get("config") or {}
    bg = _hex_rgb(cfg.get("background") or "#ffffff") or (1, 1, 1)
    if any(k in spec for k in ("mark", "layer")) and not spec.get("title"):
        add("missing-chart-title", "no chart title: give every chart a title that states its point (Knaflic 2015 ch. 5)")
    def own(s):
        return [c for c in ("x", "y") if ((s.get("resolve") or {}).get("scale") or {}).get(c) == "independent"]

    def measures(s, c):  # a category scale per panel only leaves out empty slots; a number or time scale changes what a length means
        e = (s.get("encoding") or {}).get(c) or {}
        return e.get("type") in ("quantitative", "temporal") or bool(not e.get("type") and (e.get("aggregate") or e.get("bin"))) or any(
            measures(k, c) for k in (*(s.get("layer") or []), s.get("spec")) if isinstance(k, dict))

    def label_order(e, cure):  # Vega-Lite's own order is the alphabet: April, February, January
        f = e.get("field")
        if not f or e.get("type") not in ("nominal", "ordinal") or "sort" in e or e.get("timeUnit") or e.get("bin"):
            return
        names = list(dict.fromkeys(str(r[f]) for r in rows if r.get(f) is not None))
        if names != sorted(names) and all(_ORDERED_LABEL.match(v) for v in names) and not all(_is_time(v) or _num(v) is not None for v in names):
            add("label-order", f"'{f}' has labels with an order of their own, and Vega-Lite draws them A to Z ({', '.join(sorted(names)[:3])}): add {cure}")

    outer, inner, chan = spec.get("facet") or {}, spec.get("spec") or {}, spec.get("encoding") or {}
    free = [c for c in own(spec) if measures(spec, c)]
    facets = [f for f in (outer, *(d.get(k) for d in (outer, chan) for k in ("facet", "row", "column"))) if isinstance(f, dict) and f.get("field")]
    if facets and free and not re.search(r"\b(own|different|free|independent) (\w+ )?(scale|axis|axes)|(scales?|axes) (differ|var)", seen, re.I):
        add("panel-scales", f"every panel has its own {' and '.join(free)} scale, so the same length means different values from panel to panel: share it, or say so in the title (Few 2012 p. 260)")
    if inner and outer.get("columns"):
        add("facet-columns", "\"columns\" inside \"facet\" is ignored when the chart has its own \"spec\", so every panel lands in one row: put it beside \"facet\"")
    for f in facets:
        names = {str(r.get(f["field"], "")) for r in rows}
        label_order(f, "a \"sort\" list with the names in order (null does not reach panels)")
        if f.get("type") == "nominal" and "sort" not in f and len(names) > 5 and not all(_ORDERED_LABEL.match(v) or _is_time(v) for v in names):
            add("panel-order", f"{len(names)} panels of '{f['field']}' in default (alphabetical) order: sort them by the value the message is about (Few 2012 p. 264-266; the 5-panel threshold is chartwright's)")
    if any("layer" in s and "y" in own(s) for s in (spec, inner)):
        add("secondary-axis", "two y scales in one panel: where the lines cross is set by the scales, not the data (Cairo 2019 ch. 2); use two aligned panels or index both to 100 (Few 2006 p. 117 allows a bar plus line combo; chartwright keeps the ban)")
    for mark, mdict, enc in _units(spec):
        x, y, col = enc.get("x") or {}, enc.get("y") or {}, enc.get("color") or {}
        for e in (x, y, enc.get("xOffset") or {}, enc.get("yOffset") or {}):
            label_order(e, "\"sort\": null to keep the order of the rows, or a list of the names")
        # meaningless-zero (Cairo 2019 ch. 2): a bar claims zero means something
        if mark in ("bar", "area"):
            for ax in (x, y):
                if ax.get("type") == "quantitative" and _name_tokens(ax.get("field")) & _NO_ZERO:
                    add("meaningless-zero", f"'{ax['field']}' has no meaningful zero, so bar lengths say nothing: draw a line or dots with a near-data baseline (Cairo 2019 ch. 2)")
        # time-axis gaps (Abbott 2024 9.1.1; Knaflic 2015 ch. 2; Cairo 2019 ch. 4)
        if mark in ("line", "area", "trail") and x.get("type") == "temporal" and x.get("field") and rows:
            sf = col.get("field")
            groups = {}
            for r in rows:
                groups.setdefault(r.get(sf) if sf else None, []).append(_days(r.get(x["field"])))
            for pts in groups.values():
                pts = sorted({p for p in pts if p is not None})
                if len(pts) == 2:
                    add("endpoint-only-line", "a time line with only its two ends: everything between is hidden (Cairo 2019 ch. 4); plot every period, or make it a labelled two-date slope chart")
                gaps = [b - a for a, b in zip(pts, pts[1:])]
                if len(gaps) >= 3:
                    med = sorted(gaps)[len(gaps) // 2]
                    if med and max(gaps) > 1.5 * med + 3:
                        add("uneven-time-intervals", f"a gap of {max(gaps)} days among {med}-day steps: the line runs straight over missing periods; add the empty periods (null breaks the line) or mark the gap (Abbott 2024 9.1.1; 1.5x is reader-set)")
        # band-no-coverage (Cairo 2019 ch. 5): readers misread what a band covers
        if (mark in ("errorband", "errorbar") or (mark == "area" and enc.get("y2"))) and not _COVERAGE.search(seen):
            add("band-no-coverage", "a band or error bar with no coverage stated: say what it spans (95% interval, min to max, 1 SD) in the subtitle or legend (Cairo 2019 ch. 5)")
        # heatmap-no-key (Knaflic 2015 ch. 2)
        if mark == "rect" and col.get("type") in ("quantitative", "ordinal") and "legend" in col and col["legend"] is None:
            add("heatmap-no-key", "a heatmap with its colour key hidden: readers cannot tell low from high; keep the legend or label the cells (Knaflic 2015 ch. 2)")
        rng = [c for c in ((col.get("scale") or {}).get("range") or []) if isinstance(c, str)]
        rgbs = [c for c in (_hex_rgb(c) for c in rng) if c]
        # highlight-too-much (Few 2006 p. 100; Knaflic 2015 ch. 4): grey context with too many accents
        if any(_sat(c) < 0.1 for c in rgbs) and sum(1 for c in rgbs if _sat(c) >= 0.25) > 2:
            add("highlight-too-much", "grey context with more than two accent colours: when everything is highlighted nothing is; keep one or two (Few 2006 p. 100; the cap of two is reader-set)")
        # adjacent-contrast (Abbott 2024 4.4.2; WCAG 1.4.11): touching segments need 3:1 or a separating stroke
        stacked = (mark == "bar" and col.get("field") and _shares_a_place(rows, enc, col["field"]) and any(col["field"] in r for r in rows) and not enc.get("xOffset") and not enc.get("yOffset")) or mark == "arc"
        if stacked and len(rgbs) >= 2 and not mdict.get("stroke"):
            low = [f"{a}/{b}" for a, b, p, q in zip(rng, rng[1:], rgbs, rgbs[1:]) if _contrast(p, q) < 3]
            if low:
                add("adjacent-contrast", f"touching segments {', '.join(low[:3])} under 3:1 against each other: add a 1-2 px white stroke between them (Abbott 2024 4.4.2; WCAG 1.4.11)")
        # text-contrast (WCAG 1.4.3; Abbott 2024 4.4.2): labels need 4.5:1, not the 3:1 of marks
        if mark == "text":
            c = _hex_rgb(mdict.get("color") or "")
            if c and _contrast(c, bg) < 4.5:
                add("text-contrast", f"label colour {mdict.get('color')} under 4.5:1 against the background (WCAG 1.4.3; Abbott 2024 4.4.2)")
    for k in ("labelColor", "titleColor"):
        c = _hex_rgb((cfg.get("axis") or {}).get(k) or "")
        if c and _contrast(c, bg) < 4.5:
            add("text-contrast", f"axis {k} {cfg['axis'][k]} under 4.5:1 against the background (WCAG 1.4.3; Abbott 2024 4.4.2)")
    return out


def _panels(spec):
    for k in ("vconcat", "hconcat", "concat"):
        for sub in spec.get(k) or []:
            if isinstance(sub, dict):
                yield from _panels(sub)
    if any(k in spec for k in ("mark", "layer", "spec")):
        yield spec


def lint_dashboard(specs: list) -> list[dict]:
    """Checks across a dashboard's panels or a document's charts (Few 2006 pp. 51, 142; Knaflic 2015 ch. 4)."""
    out, by_value, by_colour, marks, ramps = [], {}, {}, {}, {}
    for name, spec in specs:
        for i, p in enumerate(_panels(spec)):
            where = f"{name}#{i}"
            for mark, _, enc in _units(p):
                col = enc.get("color") or {}
                sc = col.get("scale") or {}
                if col.get("type") == "quantitative" and col.get("field"):  # one spec shares its colour scale; two files never do
                    ramps.setdefault(col["field"], {}).setdefault(name, json.dumps(sc.get("domain")))
                dom, rng = sc.get("domain"), sc.get("range")
                if isinstance(dom, list) and isinstance(rng, list):
                    for v, c in zip(dom, rng):
                        by_value.setdefault(str(v), {}).setdefault(str(c).lower(), where)
                        by_colour.setdefault(str(c).lower(), {}).setdefault(str(v), where)
                shape = tuple(sorted((k, e.get("field"), e.get("type")) for k, e in enc.items() if k in ("x", "y") and isinstance(e, dict)))
                if mark and mark != "text":
                    marks.setdefault(shape, {}).setdefault(mark, where)
    for f, doms in ramps.items():
        if len(doms) > 1 and (len(set(doms.values())) > 1 or "null" in doms.values()):
            out.append({"level": "warn", "code": "colour-scale-drift", "message": f"'{f}' is coloured in {len(doms)} separate charts and each picks its own range or classes, so one shade means different values: set one \"domain\" in all of them, cut on the values of all charts together (Rey, Arribas-Bel and Wolf 2023 p. 128-129)"})
    for v, cols in by_value.items():
        if len(cols) > 1:
            out.append({"level": "warn", "code": "colour-drift", "message": f"'{v}' is drawn in {', '.join(cols)} across panels ({', '.join(cols.values())}): one category, one colour everywhere (Knaflic 2015 ch. 4)"})
    for c, vals in by_colour.items():
        if len(vals) > 1:
            out.append({"level": "warn", "code": "colour-collision", "message": f"{c} stands for {', '.join(vals)} in different panels: a colour that means one thing here and another there misleads (Few 2006 p. 142)"})
    for shape, ms in marks.items():
        if shape and len(ms) > 1:
            out.append({"level": "warn", "code": "mixed-media", "message": f"panels showing the same fields use {', '.join(ms)}: switching chart type for variety forces a new reading per panel (Few 2006 p. 51)"})
    return out


VIEW_KEYS = ("mark", "layer", "hconcat", "vconcat", "concat", "spec")


def _held(v) -> str:
    return ("null" if v is None else str(v).lower() if isinstance(v, bool) else f"the number {v}" if isinstance(v, (int, float)) else
            f"the text '{v[:30]}'" if isinstance(v, str) else f"a list of {len(v)}" if isinstance(v, list) else "an object")


def well_formed(doc: dict) -> tuple[dict, list[dict]]:
    """A copy of a Vega-Lite spec that the lint rules can read, and one finding per part that has the wrong shape.
    A wrong part is left out of the copy. Right but unusual ones stay quiet: null, a repeated field, lists and objects as cells."""
    out = []

    def take(box, key, kinds, want, at):
        """The value when it has one of the kinds; else it goes out of the box and into the findings."""
        v = box.get(key)
        if v is None or isinstance(v, kinds):
            return v
        del box[key]
        out.append({"level": "fail", "code": "malformed", "message": f"{at}{key} is {_held(v)} where Vega-Lite takes {want}: the chart is not drawn as meant, and the rest was checked without it"})

    def sub(box, key, at):
        v = take(box, key, dict, "an object", at)
        if v is not None:
            box[key] = dict(v)
        return box.get(key) or {}

    def channel(c, at):
        c = dict(c)
        if isinstance(c.get("field"), dict):  # {"repeat": "column"}
            c["field"] = json.dumps(c["field"])
        take(c, "field", str, "the name of a column", at)
        take(c, "type", str, "a word such as quantitative", at)
        for k in ("axis", "legend", "scale"):  # Vega-Lite takes false for null (none) and true for {} (the default)
            if isinstance(c.get(k), bool):
                c[k] = {} if c[k] else None
            sub(c, k, at)
        scale = c.get("scale") or {}
        take(scale, "domain", (list, str, dict), "a list", f"{at}scale.")
        take(scale, "range", (list, str, dict), "a list", f"{at}scale.")
        take(scale, "type", str, "a word such as log", f"{at}scale.")
        return c

    def view(s, at=""):
        s = dict(s)
        if isinstance(take(s, "mark", (str, dict), "a name or an object", at), dict):
            s["mark"] = dict(s["mark"])
            take(s["mark"], "type", str, "the name of a mark", f"{at}mark.")
        data = sub(s, "data", at)
        rows = take(data, "values", (list, dict, str), "a list of rows", f"{at}data.")
        if isinstance(rows, list):
            data["values"] = [{k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in r.items()} if isinstance(r, dict) else
                              json.dumps(r) if isinstance(r, list) else r for r in rows]
        take(sub(sub(s, "config", at), "axis", f"{at}config."), "gridWidth", (int, float), "a number", f"{at}config.axis.")
        sub(sub(s, "resolve", at), "scale", f"{at}resolve.")
        if sub(s, "facet", at):
            s["facet"] = channel(s["facet"], f"{at}facet.")
            for k in ("row", "column"):
                if sub(s["facet"], k, f"{at}facet."):
                    s["facet"][k] = channel(s["facet"][k], f"{at}facet.{k}.")
        enc = sub(s, "encoding", at)
        for k in list(enc):
            many = k in ("tooltip", "detail", "order")
            here = f"{at}encoding.{k}"
            v = take(enc, k, (dict, list) if many else dict, "an object", f"{at}encoding.")
            if isinstance(v, dict):
                enc[k] = channel(v, here + ".")
            elif v is not None:
                whole = {i: x for i, x in enumerate(v)}
                enc[k] = [channel(x, f"{here}[{i}].") for i, x in enumerate(v) if x is not None and take(whole, i, dict, "an object", here + " entry ") is not None]
        for k in ("layer", "hconcat", "vconcat", "concat"):
            v = take(s, k, list, "a list of charts", at)
            if v is not None:
                whole = {i: x for i, x in enumerate(v)}
                s[k] = [view(x, f"{at}{k}[{i}].") for i, x in enumerate(v) if x is not None and take(whole, i, dict, "a chart", f"{at}{k} entry ") is not None]
        if take(s, "spec", dict, "a chart", at) is not None:
            s["spec"] = view(s["spec"], f"{at}spec.")
        return s

    clean = view(doc)
    if len(out) > 10:
        out[10:] = [{"level": "fail", "code": "malformed", "message": f"{len(out) - 10} more parts have the wrong shape"}]
    return clean, out


def _charts_in(path, doc) -> tuple[list, list[dict]]:
    """The specs a JSON file holds, each fit to be read, as (name, spec), and what is wrong with its shape."""
    def no(msg):
        return [], [{"level": "fail", "code": "not-a-spec", "message": msg + ", so nothing was checked", "spec": path}]
    if isinstance(doc, list):
        if not any(isinstance(d, dict) for d in doc):
            return no(f"the file holds {_held(doc)} without a chart in it")
        specs, found = [], [{"level": "warn", "code": "list-of-specs", "message": f"the file holds {_held(doc)}: each was checked, but Vega-Lite takes one chart per file", "spec": path}]
        for i, d in enumerate(doc):
            s, f = _charts_in(f"{path}[{i}]", d)
            specs, found = specs + s, found + f
        return specs, found
    if not isinstance(doc, dict):
        return no(f"the file holds {_held(doc)}, not a chart")
    inner = doc
    while isinstance(inner, dict) and not any(inner.get(k) for k in VIEW_KEYS[:-1]):  # other formats have a "spec" too
        inner = inner.get("spec")
    if not inner:
        return no("the object has no mark, layer, concat or spec, so it is no Vega-Lite chart")
    spec, bad = well_formed(doc)
    return [(path, spec)], [dict(f, spec=path) for f in bad]


def cmd_lint(a):
    specs, found = [], []
    for path in a.spec:
        if Path(path).suffix.lower() in (".md", ".markdown"):
            try:
                hits, done = lint_markdown(path, a.fix)
            except (OSError, UnicodeDecodeError) as e:
                print(f"cannot read {path}: {e}")
                return 2
            found += [dict(f, spec=f"{path}:{f.pop('line')}") for f in hits]
            if done and not a.json:
                print(f"{path}: {', '.join(done)}")
            continue
        try:
            doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, RecursionError) as e:
            print(f"cannot read {path}: {e}")
            return 2
        charts, hits = _charts_in(path, doc)
        specs += charts
        found += hits
    board = a.dashboard or len(specs) > 1
    for path, spec in specs:
        panels = list(_panels(spec)) if board else [spec]
        for i, p in enumerate(panels):
            where = f"{path}#{i}" if len(panels) > 1 else path
            found += [dict(f, spec=where) for f in lint_vega_lite(p)]
    if board:
        found += lint_dashboard(specs)
    if a.json:
        print(json.dumps({"spec": a.spec if board else a.spec[0], "findings": found}, indent=1))
    else:
        for f in found:
            where = f"{f['spec']}: " if (board or len(a.spec) > 1 or not specs) and f.get("spec") else ""
            print(f"{where}{f['level']}: {f['code']}: {f['message']}")
        if not found:
            print("lint: no findings")
    return 1 if any(f["level"] == "fail" for f in found) else 0


# ---------------------------------------------------------------- main
def _hoist_globals(argv):
    """Accept --json and --strict after the subcommand too (cw.py pick ... --json), by moving them to the front."""
    argv = list(argv)
    front = [f for f in ("--json", "--strict") if f in argv]
    return front + [a for a in argv if a not in ("--json", "--strict")]


def _parser():
    ap = argparse.ArgumentParser(prog="cw.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strict", action="store_true", help="exit non-zero on problems")
    ap.add_argument("--json", action="store_true", help="list, pick, lint: print JSON instead of text")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("index", help="compile kb/charts and kb/targets into kb/index.json and kb/INDEX.md").set_defaults(fn=cmd_index)
    sp.add_parser("validate", help="lint the knowledge base against kb/SCHEMA.md").set_defaults(fn=cmd_validate)
    p = sp.add_parser("list", help="chart types with their family and the question each one answers")
    p.add_argument("--family", help="only this family, e.g. ranking"); p.add_argument("--target", help="only charts this target can draw"); p.set_defaults(fn=cmd_list)
    p = sp.add_parser("show", help="sections of a chart or target file")
    p.add_argument("slug", help="chart or target, as 'list' and 'targets' print it")
    p.add_argument("--section", nargs="*", help="when, not, substitutes, evidence, accessibility, build, notes or all (default when not substitutes)")
    p.add_argument("--target", help="with --section build: only the recipe for this target"); p.set_defaults(fn=cmd_show)
    p = sp.add_parser("pick", help="ranked charts for a question, with reasons and warnings")
    p.add_argument("--question", default="", help="what the reader wants to know, in plain words"); p.add_argument("--shape", help="column kinds, e.g. time,q or n,n,q ('data' guesses them)")
    p.add_argument("--series", type=int, help="number of series, held against the cap of each chart"); p.add_argument("--categories", type=int, help="number of categories, held against the cap of each chart")
    p.add_argument("--target", help="mark down charts this target cannot draw well"); p.add_argument("--top", type=int, default=3, help="how many picks to print (default 3)"); p.set_defaults(fn=cmd_pick)
    p = sp.add_parser("data", help="profile a CSV: column kinds, ranges, a guess at the shape, problems to settle first")
    p.add_argument("data", help="the CSV file"); p.set_defaults(fn=cmd_data)
    p = sp.add_parser("build", help="turn a CSV and column names into a chart for one target")
    p.add_argument("--chart", required=True, help="chart slug from 'list', or table"); p.add_argument("--target", required=True, help="where it will be drawn: markdown, vega-lite, pptx and so on (see 'targets'); table: markdown, html, terminal")
    p.add_argument("--data", "--in", dest="data", required=True, help="the CSV file"); p.add_argument("--x", required=True, help="column of categories or times; scatter and bubble: the first number")
    p.add_argument("--y", help="column of values; table: one or more, with commas between them; not needed for histogram (it counts --x)")
    p.add_argument("--series", help="column that splits the values into series; sankey: the target, heatmap: the row, bubble: the size, quadrant: the label")
    p.add_argument("--y2", help="second numeric column: bullet target, range-band upper bound"); p.add_argument("--title", help="chart title (default 'y by x')")
    p.add_argument("--out", help="file to write (default: print the chart)"); p.add_argument("--png", help="matplotlib/pptx/xlsx/docx: the file the generated script writes (chart.png, chart.pptx, chart.xlsx, chart.docx)")
    p.add_argument("--html", action="store_true", help="wrap a web spec in a standalone page")
    p.add_argument("--flag", nargs="*", help="mermaid: showData, namedSeries; vega-lite: dataByUrl, container; table: total; table and charts over time: keepOrder; line, area, column: joinGaps")
    p.add_argument("--source", help="vega-lite/docx: 'Source: X, year' subtitle inside the image; table: a line below it")
    p.add_argument("--decimals", type=int, choices=range(0, 13), metavar="N", help="table: decimals of every number column (default: those of the data)")
    p.add_argument("--forecast-from", help="vega-lite line/multi-line/step: x value where the forecast starts (dashed from there)")
    p.add_argument("--highlight-latest", action="store_true", help="vega-lite line/multi-line/step: dot and label on the newest point only")
    p.add_argument("--focus", metavar="NAME[,NAME]", help="the series the chart is about, or the bar when there is no --series: it gets the colour, all others one grey (vega-lite, docx, chartjs, quickchart, matplotlib)")
    p.add_argument("--partial-from", help="vega-lite line/multi-line/step: x value where an incomplete period starts (dashed, labelled 'partial')")
    p.add_argument("--log-y", action="store_true", help="vega-lite line/multi-line/step/scatter: log y axis, titled as such")
    p.add_argument("--agg", choices=["sum", "mean", "none"], help="how rows with the same category and series combine (default sum; charts that draw every row, such as scatter and boxplot: none)")
    p.add_argument("--weight", help="combine such rows into the average weighted by this column: the rate of the whole, when it is what the rate is of (population, orders)")
    p.set_defaults(fn=cmd_build, usage=p.error)
    p = sp.add_parser("render", help="draw a built spec, or run a built script")
    p.add_argument("--target", required=True, help="the target it was built for"); p.add_argument("--in", dest="infile", required=True, help="the spec or script")
    p.add_argument("--out", required=True, help="file to write; the ending picks the format (svg, png, pdf, html)"); p.add_argument("--scale", type=float, default=2.0, help="vega-lite png: size factor (default 2)"); p.set_defaults(fn=cmd_render)
    p = sp.add_parser("new-chart", help="start a chart file from the template")
    p.add_argument("slug", help="file name without .md"); p.add_argument("--name", required=True, help="the name a reader sees"); p.add_argument("--family", required=True, choices=FAMILIES, help="the family it belongs to")
    p.add_argument("--shapes", nargs="*", help="column kinds it takes, e.g. n,q time,q"); p.add_argument("--force", action="store_true", help="overwrite an existing file"); p.set_defaults(fn=cmd_new_chart)
    p = sp.add_parser("new-target", help="start a target file from the template")
    p.add_argument("slug", help="file name without .md"); p.add_argument("--name", required=True, help="the name a reader sees")
    p.add_argument("--kind", required=True, choices=["markdown", "web", "image", "office", "terminal"], help="the kind of output"); p.add_argument("--force", action="store_true", help="overwrite an existing file"); p.set_defaults(fn=cmd_new_target)
    p = sp.add_parser("note", help="append a dated note to a chart or target file")
    p.add_argument("slug", help="chart or target"); p.add_argument("text", help="the note"); p.set_defaults(fn=cmd_note)
    sp.add_parser("doctor", help="which renderers this machine has").set_defaults(fn=cmd_doctor)
    p = sp.add_parser("lint", help="integrity checks on Vega-Lite specs (lie factor, uneven time, colour; several specs or --dashboard adds cross-panel checks) and on the tables of Markdown files")
    p.add_argument("spec", nargs="+", help="Vega-Lite JSON or Markdown files")
    p.add_argument("--fix", action="store_true", help="Markdown files GitHub renders: right-align number columns and escape pipes inside backticks, in place (a Jekyll site needs no escape there)")
    p.add_argument("--dashboard", action="store_true", help="lint each concat panel and check colours and chart types across panels"); p.set_defaults(fn=cmd_lint)
    sp.add_parser("targets", help="list the render targets and how often each was tested").set_defaults(fn=cmd_targets)
    p = sp.add_parser("tested", help="record a platform test for a target")
    p.add_argument("slug", help="the target"); p.add_argument("--platform", required=True, help="Windows, macOS, Linux, or a host name"); p.add_argument("text", help="what was drawn, with which version"); p.set_defaults(fn=cmd_tested)
    return ap


def main(argv=None):
    global STRICT
    for stream in (sys.stdout, sys.stderr):  # Unicode sparklines on a cp1252 Windows console
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = _parser().parse_args(_hoist_globals(argv if argv is not None else sys.argv[1:]))
    STRICT = a.strict
    if getattr(a, "target", None) == "markdown":
        a.target = "mermaid"  # one target: "Markdown (Mermaid)"
    try:
        rc = a.fn(a) or 0
        sys.stdout.flush()
    except OSError as e:
        if e.errno == errno.EPIPE or (e.errno == errno.EINVAL and e.filename is None):  # `| head` has what it wanted
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            return 0
        if not isinstance(e, FileNotFoundError):
            raise
        print(f"note: {e}")
        rc = 1
    except ValueError as e:
        print(f"note: {e}")
        rc = 1
    except KeyError as e:
        if e.args != (None,):
            raise
        print(f"note: {_needs_series(a.chart)}")  # a builder read the column that was not given
        rc = 1
    wanted_file = a.fn is cmd_render or (a.fn is cmd_build and a.out)
    return rc if STRICT or wanted_file else 0


if __name__ == "__main__":
    sys.exit(main())
