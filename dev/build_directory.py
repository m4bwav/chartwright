"""Build directory/: the Markdown/JSON-only copy of chartwright submitted to the Claude directory.

The directory accepts only Markdown, text, JSON, YAML and raster images from
non-Verified organizations, so the CLI, templates, tests and evals stay in the
full repository. Run: python dev/build_directory.py
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "directory"
ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".gif", ".webp"}
SKIP_NAMES = {"agents.md", "claude.md", "claude.local.md"}

NOTE = """# chartwright (directory edition)

Skills and the chart knowledge base only. The standard-library CLI
(`scripts/cw.py`: pick, build, lint, data, validate), tests, examples and evals live in the
full repository: https://github.com/m4bwav/chartwright. Where a skill says
`cw.py <command>`, clone that repository and run it from
there; everything else works as is.

"""


def copy_tree(src: Path, dst: Path) -> int:
    n = 0
    for f in src.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in ALLOWED or f.name.lower() in SKIP_NAMES:
            continue
        if f.stat().st_size > 250_000:
            raise SystemExit(f"too big for the directory: {f}")
        t = dst / f.relative_to(src)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, t)
        n += 1
    return n


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / ".claude-plugin").mkdir(parents=True)
    n = copy_tree(ROOT / "skills", OUT / "skills") + copy_tree(ROOT / "kb", OUT / "kb")
    meta = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    meta["description"] = (
        "Evergreen chart and graph skills: an evidence-based knowledge base of chart types (when to use, "
        "when not to, substitutes, perceptual evidence) and sixteen render targets (Mermaid, Vega-Lite, "
        "ECharts, Plotly, Python PNG/SVG, PowerPoint, Excel, Google Sheets and more), plus a curation skill "
        "that grows the knowledge base. The chooser and builder CLI (cw.py) is in the GitHub repository."
    )
    for k in ("hooks", "mcpServers", "commands"):
        meta.pop(k, None)
    (OUT / ".claude-plugin/plugin.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    shutil.copy2(ROOT / ".claude-plugin/icon.png", OUT / ".claude-plugin/icon.png")
    shutil.copy2(ROOT / "LICENSE", OUT / "LICENSE")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    (OUT / "README.md").write_text(NOTE + readme, encoding="utf-8")
    total = sum(1 for p in OUT.rglob("*") if p.is_file())
    if total > 512:
        raise SystemExit(f"{total} files, over the 512 limit")
    print(f"directory/: {total} files ({n} from skills and kb)")


if __name__ == "__main__":
    main()
