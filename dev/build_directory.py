"""Build directory/, the Markdown and JSON copy of chartwright for a plugin directory that takes no scripts.

Run: python dev/build_directory.py           rebuild it
     python dev/build_directory.py --check   name each file of it that is behind

directory_copy.py does the work. Here is what this repository sets for itself.
"""
import sys

from directory_copy import Copy

NOTE = """# chartwright (directory edition)

Skills and the chart knowledge base only. The standard-library CLI
(`scripts/cw.py`: pick, build, lint, data, validate), tests, examples and evals live in the
full repository: https://github.com/m4bwav/chartwright. Where a skill says
`cw.py <command>`, clone that repository and run it from
there; everything else works as is.

"""
DESCRIPTION = (
    "Evergreen chart and graph skills: an evidence-based knowledge base of chart types (when to use, when not to,"
    " substitutes, perceptual evidence) and sixteen render targets (Mermaid, Vega-Lite, ECharts, Plotly, Python "
    "PNG/SVG, PowerPoint, Excel, Google Sheets and more), plus a curation skill that grows the knowledge base. "
    "The chooser and builder CLI (cw.py) is in the GitHub repository."
)

if __name__ == "__main__":
    sys.exit(Copy(NOTE, DESCRIPTION, trees=("skills", "kb"), branch="master").main(sys.argv[1:]))
